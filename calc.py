print ('start imports !')
from os import path
import re
from csv import DictReader
from datetime import datetime as dt

# from module import *
from time import perf_counter
from functools import reduce

print ('import pandas !')
import pandas as pd
print ('import numpy !')
from numpy import histogram, arange, ceil, sum, linspace, squeeze, array, asarray
import scipy.stats as sps
from statsmodels.distributions.empirical_distribution import ECDF

print('import actype')
from actype import ACType, import_actype, aircraft_types
print('import utils')
import utils
# from utils import get_command_parameters
print('import import_data')
from import_data import import_flights, process_flights, setup_filenames
print('import actype')
from mwg import calc_values_ij, calc_py0, Pz1000,  Pz0, FnT, T_Error, Nc1, Nc2, lambda_xz, MWG_speeds, Tr, Nr
#print('import charts')
#from charts import do_chart_display, plot_flights, start_chart_display, plot_flight_interpolated
print('import flights')
from flight import *

print('import matplotlib')
import matplotlib.pyplot as plt
print('import cartopy')

from cartopy.io import shapereader
import cartopy.crs as ccrs
from plot import plot_firs

print('import math')
from math import comb
print('import sys')
import sys
print ('done imports !')

# default report step number of reports
REPORT_STEP = 5

# change this value to True to redirect the output from the console to a file called 'terminal.txt
REDIRECT_TO_FILE = False
if REDIRECT_TO_FILE:
    sys.stdout = open('terminal.txt','w')

"""
# replace with the drive where the data repository is located
DRIVE = '.'
SAMPLE_FILENAME = 'data/canada_sample.csv'
# path to the file in the data repository
FILENAME = DRIVE+'\\'+ SAMPLE_FILENAME
"""

# FOX process v1.0
# change this to the appropriate filename for processing
# This particular file contains only 2 parallel flights, for testing purposes

# FILENAME = 'c:\\Data\\NAVCANADA\\filtered.csv'
# FILENAME = 'NAVP_sample.csv'
# FILENAME = 'navcanada.csv'
# FILENAME = './NAVP_20250801.csv'
FILENAME = "c:/Data/AVIANS/Reykjavik_20260801.csv"
# FILENAME = "./NAVP_LATERAL.csv"

# filter contains a list of flight ids to process
# filter = [1790943,1790923,1790983,1790982, 1790996] 

# Setup a list for filtering specific flight IDs.
# If a flight should be included in the processing,
# its ID should be added to this list.

filter = []
# filter = [1740474,1741251,1740873,1740977]

if __name__ == '__main__':
    
    filename, outfile, source = setup_filenames(f=FILENAME)    
    
    # To control the frequency of position reports used for different sources, 
    # use the 5th position report for the UK, CANADA and ICELAND (surveillance),
    # and all position reports for NY and Santa Maria (ADS-C)
    if source in (NEWYORK,PORTUGAL):
        step = 1
    else:
        step = REPORT_STEP

    st = perf_counter()
    print (" Starting import of flights")
    # flight_list, flights_second, results_filename = import_flights(filename, filter = filter, report_step = step, ANSP = source)
    flight_list, dummy, results_filename = import_flights(filename, filter = filter, report_step = step, ANSP = source)
    print(f'Finished importing flights, took {perf_counter()-st} !')


    # prepare the CSV output for the flight list
    flight_csv = []
    columns = ['ID','CALLSIGN','ELAPSED_SURVEILLANCE(H)','ELAPSED_PROFILE(H)','ACTYPE','WTC','PBCS','CODE','OTS','PROFILE_REPORTS','SURVEILLANCE_REPORTS','INTERPOLATED_REPORTS',
               'MIN_FL','MAX_FL','ENTRY_LAT','ENTRY_LONG','ENTRY_TIME','EXIT_LAT','EXIT_LONG','EXIT_TIME','SURVEILLANCE_START','SURVEILLANCE_FINISH']
    
    # filter the flights list based on altitudes
    print ('applying filters')
    """
    if len(filter)>0:
        new_flights = { id:flight for id, flight in flight_list.items() if flight.id in filter and flight.acdimensions != None and len(flight.interpolated) != 0  and flight.max_fl >= 288.00 and flight.min_fl <= 412.00}
    else:
        new_flights = flight_list
    """

    discarded_flights = {}
    usable_flights = {}

    # variable to hold the dimensions of the flights
    dimensions = []
    mean_dimensions = None

    for i in flight_list:
        flight : Flight = flight_list[i]        

        description = flight.get_description()
        if description != None:
            flight_csv.append(description)

        # calculate average dimensions
        if flight.acdimensions == None:
            flight.acdimensions = get_actype(flight.actype)        
        if flight.acdimensions.wtc == 'ALL':
            print(f'Flight {flight.id}, aircraft type {flight.actype} not known, using {flight.acdimensions}')
        
        if flight.acdimensions == None:
            continue

        profile_fixes = list(map(lambda a:[flight.id, a.lat, a.long, a.timestamp_bin], flight.profile))
        surveillance_fixes = list(map(lambda a:[flight.id, a.lat, a.long, a.timestamp_bin, a.fl,a.cte], flight.surveillance))
        interpolated_fixes = list(map(lambda a,b :[flight.id, a[0], a[1], dt.fromtimestamp(b), a[2]], flight.interpolated.values(), flight.interpolated.keys()))

        if len(surveillance_fixes) == 0:
            print(f'Flight with id {i} and callsign {flight.callsign} was discarded, contains no surveillance reports.')
            continue

        if (filter == [] or flight.id in filter) and len(flight.interpolated) != 0  and flight.max_fl >= 28800.0 and flight.min_fl <= 41200.0:
            usable_flights[i] = flight
            dim = [flight.elapsed_time_surveillance /3600, flight.acdimensions.wingspan/1852, flight.acdimensions.length/1852, flight.acdimensions.height/1852, flight.average_speed_interpolated()]
            # print('Flight id:{} ; Flight acid:{} ; Flight time:{} hours ; Dimensions:{} ; AC Type:{}; Av.Horz.Speed {}'.format(i.id, i.acid, round(i.elapsed_time_surveillance()/3600,2), dim[1:4], i.actype, i.average_speed_interpolated()))
            dimensions.append(dim)
        else:
            discarded_flights[i] = flight
            print(f'Flight with id {i} and callsign {flight.callsign} was discarded.')
            if len(flight.profile) == 0:
                print('\tUnable to load cleared profile')
            if len(flight.interpolated) == 0:
                print(f'\tUnable to create interpolated profile.')
            
            flight.set_min_max_fl()

            if flight.max_fl < 28700.0:
                print(f'\tThe flight was always below RVSM.')
            if flight.min_fl>41300.0:
                print(f'\tThe flight was always above RVSM.')

    print("Calculating mean dimensions for all aircraft.")
    try:    
        if dimensions is not None and len(dimensions) != 0:
            mean_dimensions = asarray(dimensions).mean(axis=0)
        else:
            raise ValueError("No list of dimensions available")
            
    except Exception as e:
        print(f"Error calculating mean dimensions: {e}.")
        exit(1)
    
    pd.DataFrame(flight_csv,columns=columns).to_csv('flights.csv', index=False, sep=';')

    print("Calculate total flight time !")
    flights = list(usable_flights.values())

    flight_count = len(flights)
    if flight_count <= 1:
        print ('To calculate pairs of proximate flights, at least 2 flights are required. Not enough flights, stopping execution.')
        exit(0)

    # Create a dataframe to hold the pairs of flights that are proximate, with the relevant information for each pair, to be saved later on as a csv file
    # Maybe replace with a list, to avoid the overhead of pandas, and convert to dataframe at the end.
    pairs = pd.DataFrame(columns=['PAIR_DIRECTION','TRACK','ID_1','CALLSIGN_1','TOTAL_TIME_1 (Sec)','ID_2','CALLSIGN_2','TOTAL_TIME_2 (Sec)',
                                  'START_TIME','FINISH_TIME'
                                  # ,'COMMON_TIME'
                                  ,'PROX_START','PROX_FINISH','dVx (Knots)','dVy (Knots)','dVz (Knots)',
                                  'PY0','PY0_OLD','Pz','TIME_OVERLAP (Sec)','TIME_LATERAL (Sec)','TIME_VERTICAL (Sec)','OCCUP','OCCUP_VERT','OCCUP_LAT',
                                  'OCCUP_OVERLAP','CRij_OVERLAP','CRij_VERT','CRij_LAT'])

    sumCR_overlap = 0.0
    sumCR_vertical = 0.0
    sumCR_lateral = 0.0

    # performance calculations
    c = 1
    time_spent = 0
    time_of_start = perf_counter()
    
    # calculate number of possible pairs
    combs = comb(flight_count, 2)

    # dataframe to hold the computed global results
    results = []
        
    # calculate total flight time and average flight time per flight
    total_flight_time = reduce(lambda a, b : a + b, list( map( lambda a : a.elapsed_time_surveillance, flights)))
    hours_per_flight = round(total_flight_time/3600/flight_count,2)
        
    print(f'Total flight time: {total_flight_time} seconds; {round(total_flight_time/3600,2)} hours; { hours_per_flight} hours/flight')

    # record the global results calculated so far, to be saved later on as a csv file
    results.append(['Flight count',flight_count])
    results.append(['Total flight time (hours)',round(total_flight_time/3600,2)])
    results.append(['Mean flight time (hours)',mean_dimensions[0]])
    results.append(['Mean lambda_x',mean_dimensions[2]])
    results.append(['Mean lambda_y',mean_dimensions[1]])
    results.append(['Mean lambda_z',mean_dimensions[3]])
    results.append(['Mean Vxy',mean_dimensions[4]])    
    
    total_time_lat_vert = 0
    total_flight_time = 0
    total_time_lateral_pairs = 0
    total_time_vertical_pairs = 0
    total_time_overlap = 0
    total_py0 = 0

    ALT_MAX = 1100 # maximum altitude difference to consider for the calculations, in feet
    calc_values_ij.iterations = 0

    # """ remove the hashtag to comment out the plotting section if needed
    # FOX process v1.0
    # Plot the routes of all usable flights using Lambert Conformal Conic projection

    #   Flag to control whether to draw the map or not
    DRAW_MAP = False
    
    if DRAW_MAP:
        fig = plt.figure(figsize=(16, 12))
        proj = ccrs.LambertConformal(central_longitude=-27, standard_parallels=(40, 70))
        
        # prepare the axes with the specified projection
        # and the map legends
        ax = plt.axes(projection=proj)
        ax.set_title("Flight Routes & FIR Boundaries (Interpolated) - Lambert Conformal Conic", fontsize=14, fontweight='bold')
        ax.legend(loc="lower left", fontsize="small", ncol=3, framealpha=0.9)
        ax.gridlines(draw_labels=True, zorder=0)
        plt.tight_layout(rect=(0, 0, 0.78, 1))

        # plot the fir boundaries on the map
        plot_firs(ax)
        
        # Extended extent to show all FIRs: western Atlantic to Northern Europe
        ax.set_extent([-45, -12, 47, 15], crs=ccrs.PlateCarree())
        for flight in flights:
            if flight.interpolated and len(flight.interpolated) > 1:
                lats = [v[0] for v in flight.interpolated.values()]
                lons = [v[1] for v in flight.interpolated.values()]
                route, = ax.plot(lons, lats, alpha=0.7, label=flight.callsign, transform=ccrs.PlateCarree())
                track = list(flight.interpolated.values())
                marker = track[len(track) // 2]
                ax.text(marker[1], marker[0], "✈", color=route.get_color(), fontsize=12,
                        ha="center", va="center", rotation=90 - marker[3],
                        rotation_mode="anchor", transform=ccrs.PlateCarree(), zorder=3)
       
        plt.show()

    # interval between successive interpolated reports
    TIME_STEP = 15

    print ('Start collision risk calculations!')
    for i in range(0, flight_count - 1):    
        flight_i: Flight = flights[i]        

        #  check if dimensions are available, if not skip the flight
        if flight_i.acdimensions != None:            
            
            # calculate the pairs with the flights that come after flight_i in the list, to avoid repeating pairs and comparing a flight with itself
            for flight_j  in flights[i + 1:]:                
                
                # start performance timer
                time1 = perf_counter()

                # calculate several values related to proximity and occupancy
                # the time results are already multiplied by the TIME_STEP within calc_values_ij
                
                ots_track, occup, occup_vert, occup_horz, occup_overlap, start, finish,  prox_start, prox_finish,\
                CRij_overlap, CRij_vertical, CRij_lateral , Pz, ave_rel_speed, direction, py0, pair_flight_time,\
                time_lat, time_vert, time_overlap = \
                    calc_values_ij(flight_i, flight_j, step = TIME_STEP, alt_min = ALT_THRESHOLD_SAME, alt_max = ALT_THRESHOLD_1000)

                # calculate global occupancies and py0

                # duration of simultaneous presence in the airspace
                common_time = (finish - start) * 2 

                # accumulate total flight time for all pairs        
                total_flight_time += pair_flight_time

                # accumulate total time for lateral, vertical, and overlap proximity pairs
                total_time_lat_vert += (time_lat + time_vert) * 2 
                total_time_lateral_pairs += time_lat * 2
                total_time_vertical_pairs += time_vert * 2
                total_time_overlap += (time_overlap * 2)
                
                # accumulate total py0 weighted by pair flight time
                total_py0 += py0 * pair_flight_time

                # if the pairs are proximate
                if occup != 0.0:
                    # calculate py0 for the current pair of flights, using the older method
                    py0_old = calc_py0(flight_i, flight_j)
                    
                    # record results to save later on
                    # if True or CRij_lateral > 1 or CRij_vertical>1 or CRij_vertical <0 or Pz > 1 or py0 >= 1:
                        
                    pairs.loc[len(pairs)]=[TRAFFIC_TYPE[direction], TRACK[ots_track], flight_i.id, flight_i.callsign, flight_i.elapsed_time_surveillance, flight_j.id, flight_j.callsign, flight_j.elapsed_time_surveillance, dt.fromtimestamp(start), dt.fromtimestamp(finish),
                        dt.fromtimestamp(prox_start),dt.fromtimestamp(prox_finish), ave_rel_speed[0], ave_rel_speed[1], ave_rel_speed[2],
                        py0, py0_old, Pz, time_overlap, time_lat, time_vert, occup, occup_vert, occup_horz, occup_overlap, CRij_overlap, CRij_vertical, CRij_lateral]
                                        
                    # get sum dimensions of both aircraft, not used
                    # dimensions = [ flight_i.acdimensions.length+flight_j.acdimensions.length, flight_i.acdimensions.wingspan+flight_j.acdimensions.wingspan, flight_i.acdimensions.height + flight_j.acdimensions.height]
                    
                    # calculate CRij
                    # CRij = calc_CRz(py0, dimensions=dimensions, Sx = 2*30, Ez = occupancy, speed=speeds)
                    
                    # lambda_z = max(flight_i.acdimensions.height, flight_j.acdimensions.height)
                    # lambda_x = max(flight_i.acdimensions.length, flight_j.acdimensions.length)
                    # lambda_y = max(flight_i.acdimensions.wingspan, flight_j.acdimensions.wingspan)

                    
                    # CR_overlap = CRij_overlap # * lambda_x / 30  
                    # CR_vertical = py0 * CRij_vertical # * lambda_x/ 30
                    #CR_lateral = CRij_lateral

                    sumCR_overlap  += CRij_overlap
                    sumCR_vertical += py0 * CRij_vertical
                    sumCR_lateral  += CRij_lateral

                else:
                    # print('No interaction:',ave_rel_speed)
                    pass
                
                time_spent += (perf_counter()-time1)

                if c % 100 == 0:
                    print ('\r',c,'/',combs,'   ',flight_i.callsign,' x ',flight_j.callsign, 'total time is ',round(time_spent,2),'seconds, average time/pair:',round(time_spent/c,3),'     iterations:',calc_values_ij.iterations,'     ', end='' )
                c+=1
        else:
            print("No dimensions for {}, actype is {}".format(flight_i.acid, flight_i.actype))
    
    # calculate average speed of pairs that interact
    try:
        ave_speeds = pairs[['dVx (Knots)','dVy (Knots)','dVz (Knots)']].mean()    
    except RuntimeError as error:
        print('Calc.py, line 334 - ',error)

    results.append(['Flight count',len(flights)])
    results.append(['Pair count',len(pairs)])
    
    results.append(['Time with vertical pairs (Sec)',total_time_vertical_pairs])
    results.append(['Time with with lateral pairs (Sec)',total_time_lateral_pairs])
    results.append(['Time with overlapping pairs (Sec)',total_time_overlap])
    
    results.append(['Mean absolute dVx', abs(ave_speeds.iloc[0])])
    results.append(['Mean absolute dVy', abs(ave_speeds.iloc[1])])
    results.append(['Mean absolute dVz', abs(ave_speeds.iloc[2])])    

    print ('\rTotal pairs:',c,' in ',round(time_spent,2),'seg. , average time/pair:',round(time_spent/c,3),'     ', end='')
   
    # check if the multiplication by TIME_STEP is correct
    total_CR_overlap = (2 * TIME_STEP * sumCR_overlap) / total_flight_time
    total_CR_vertical = (2 * TIME_STEP * sumCR_vertical) / total_flight_time
    total_CR_lateral = (2 * TIME_STEP * sumCR_lateral) / total_flight_time

    results.append(['CR Overlap', total_CR_overlap])
    results.append(['CR Vertical', total_CR_vertical])
    results.append(['CR Lateral', total_CR_lateral])
    results.append(['Vertical occupancy',total_time_vertical_pairs/total_flight_time])
    results.append(['Lateral occupancy',total_time_lateral_pairs/total_flight_time])
    results.append(['Occupancy',total_time_lat_vert/total_flight_time])
    results.append(['Horizontal overlap',total_time_overlap/total_flight_time])
    results.append(['Py0',total_py0 / total_flight_time])
    # TODO add the mean kinetic term to the results.

    pairs.to_csv(outfile, index=False, sep=';')

    results = pd.DataFrame(results).rename({0:'Item',1:'Value'}, axis='columns')
    results.to_csv(results_filename,sep=',', decimal='.' , index=False)
    print('\n', results)
    print('Iterations:', calc_values_ij.iterations)
    print('Processing complete !')

    
if REDIRECT_TO_FILE:
    sys.stdout.close()
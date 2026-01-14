from crc import Configuration
from crc import Calculator
import multiprocessing
import struct
from itertools import combinations
from itertools import islice 
import csv

#multithreaded function which calcultes small chuncks.

def calc_errors(number,bit_error_count, data, dat_orig_crc,crc_calc, pairs, calcualted_numbers):

    #helper variables
    done = 0
    error = 0
    max_distance = 0
    min_distance = 999999
    median_distance = []

    #iterate through data collection
    for pair in pairs:
        intermediate_data = data
        for value in pair:
            intermediate_data = struct.pack(">Q" , (struct.unpack(">Q",intermediate_data)[0] ^(1<<value))) #xor bit at pos value
        if crc_calc.checksum(intermediate_data) == dat_orig_crc: #calculate checksum and compare to original checksum
            error= error +1
            if len(pair)>1:
                distance_array = []
                for i in range(len(pair)):
                    for j in range(i+1,len(pair)):
                        distance_array.append(abs(pair[i]-pair[j])) #calculate distances of bit errors in pair
                
                median_distance.append(sum(distance_array) / len(distance_array)) #add median distance to array 
                if(max(distance_array)>max_distance):
                    max_distance = max(distance_array) #updated max error distance
                if(min(distance_array)<min_distance):
                    min_distance = min(distance_array) #updated min error distance   
        done+=1

    if len(median_distance)>=1:
        median_distance = sum(median_distance) / len(median_distance) #calculate median distance of all errors
    else:
        median_distance=9999999
    calcualted_numbers[number] = [bit_error_count,done,error,max_distance,min_distance,median_distance]
    return 
    


def main():
    #changeable data definitions 
    data = struct.pack(">Q",15352856648520921629) #input date which is checked 
    length = len(data)*8                          #len of the crc
    max_error_count = 7                           #max amount of bitflips == errors
    poly=0xAA#5b#98#eb #ea #9b                    #polygon of crc
    element_length = 200000                       #max number of elements for each process to calculate

    #crc config
    lte = Configuration(
    width=8,
    polynomial=poly,
    init_value=0x00,
    final_xor_value=0xFF,
    reverse_input=False,
    reverse_output=False)

    crc_calc = Calculator(lte)
    dat_orig_crc = crc_calc.checksum((data))

    #multiprocess management data 
    manager = multiprocessing.Manager()
    calcualted_numbers = manager.dict()
    jobs = []
    i=0

    #preperation for al possible error combinations
    bit_error_index = []
    for li in range(0,length):
        bit_error_index.append(li)
    for bit_error_count in range(1,max_error_count+1):
        comps = combinations(bit_error_index, bit_error_count) #get combinations 
        done = False
        while not done: #split combinations for each process
            bufferlist = []
            for item in islice(comps, element_length):
                bufferlist.append(item)
            if len(bufferlist)< element_length:
                done = True
            p = multiprocessing.Process(target=calc_errors, args=(i,bit_error_count, data,dat_orig_crc,crc_calc, bufferlist,  calcualted_numbers))
            jobs.append(p)
            p.start()
            i=i+1

    for process in jobs: #join processes if splitting is done and wait for completion
        process.join()

    #start data preparation
    #lists are used for easy management of individual data slices
    donelist = []
    errorlist = []
    max_distance_list = []
    min_distance_list = []
    median_distance_list = []

    
    uberschrift = ["         "]
    for help in range (0,bit_error_count):
        uberschrift.append("Error     " + str(help+1)) #prepare titles for csv
        
        #prepare filed elements with neutral values
        donelist.append(0)
        errorlist.append(0)
        max_distance_list.append(0)
        min_distance_list.append(999999)
        median_distance_list.append([])

    for calcsteps in range(0,i): #start calculation of each individual slice
        donelist[calcualted_numbers[calcsteps][0]-1]+=calcualted_numbers[calcsteps][1]
        errorlist[calcualted_numbers[calcsteps][0]-1]+=calcualted_numbers[calcsteps][2]

        if calcualted_numbers[calcsteps][3]>max_distance_list[calcualted_numbers[calcsteps][0]-1]:
            max_distance_list[calcualted_numbers[calcsteps][0]-1]=calcualted_numbers[calcsteps][3]

        if calcualted_numbers[calcsteps][4]<min_distance_list[calcualted_numbers[calcsteps][0]-1]:
            min_distance_list[calcualted_numbers[calcsteps][0]-1]=calcualted_numbers[calcsteps][4]

        median_distance_list[calcualted_numbers[calcsteps][0]-1].append(calcualted_numbers[calcsteps][5])
    
    for calcsteps in range(0,max_error_count):
        median_distance_list[calcsteps]=sum(median_distance_list[calcsteps]) / len(median_distance_list[calcsteps])
    

    #prepare csv export
    dtitlelist=[("Done     ")]
    dtitlelist.extend(donelist)

    etitlelist=[("Error    ")]
    etitlelist.extend(errorlist)

    max_dtitlelist=[("MAX D    ")]
    max_dtitlelist.extend(max_distance_list)

    min_dtitlelist=[("Min D    ")]
    min_dtitlelist.extend(min_distance_list)

    median_dtitlelist=[("MED D    ")]
    median_dtitlelist.extend(median_distance_list)

    resultlist=[]
    resultlist.append(dtitlelist)
    resultlist.append(etitlelist) 
    resultlist.append(max_dtitlelist)  
    resultlist.append(min_dtitlelist) 
    resultlist.append(median_dtitlelist)

    #export file
    filename = "output_" +str(poly)+".csv"

    with open(filename, "w", newline='') as file:
        writer =csv.writer(file,delimiter=",")
        writer.writerow(uberschrift)
        writer.writerows(resultlist)
   
  
if __name__ == "__main__":
    main()
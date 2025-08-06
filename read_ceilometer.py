import numpy as np
import pandas as pd


def read_file(infile):
    all_the_info = {}
    with open(infile, 'rb') as fid:
        for line in fid:
            if b'\x01' in line:
                all_the_info = read_record(line, fid, all_the_info)
            elif line.decode('ascii').split(' ')[1].startswith("CT"):
                # vaisala
                #msg = "reading of text file with control characters stripped is not yet implemented, please use csv file"
                #raise NotImplementedError(msg)
                all_the_info = read_vaisala_record(line, fid, all_the_info, text=True)
            else:
                # when first line in file does not start with "CT"
                pass
    all_the_info_df = pd.DataFrame(all_the_info).transpose().reset_index()
    return all_the_info_df.rename(columns={"index":"Timestamp"})


def read_vaisala_record(line, fid, all_the_info, text=False):
    """
    Read data for Vaisala ceilometer
    """
    try:
        if text:
            timestamp, ident = line.decode("ascii").strip().split(" ")
            line2 = next(fid)[27:].decode("ascii").strip()  # cloud base height info
            while "  " in line2:
                line2 = line2.replace("  ", " ")
            line3 = next(fid)[27:].decode("ascii").strip()  # measurement info
            while "  " in line3:
                line3 = line3.replace("  ", " ")
            backscatter_lists = []
            line4 = next(fid)[27:].decode("ascii").strip()
            while line4 != "":
                backscatter_lists.append(line4[3:])
                line4 = next(fid)[27:].decode("ascii").strip()
        else:
            timestamp, ident = line.decode("ascii").split(" ")
            line2 = next(fid)  # cloud base height info
            while "  " in line2:
                line2 = line2.replace("  ", " ")
            line3 = next(fid)  # measurement info
            while "  " in line3:
                line3 = line3.replace("  ", " ")
            backscatter_lists = []
            line4 = next(fid)
            while line4 != "":
                backscatter_lists.append(line4[3:])
                line4 = next(fid)
        all_the_info[timestamp] = {}
        bases_warnings, cbh1, cbh2, cbh3, alarms = line2.split(" ")
        number_bases = bases_warnings[0]
        warning_level = bases_warnings[1]
        (scale, mode, pulse_energy_percent, laser_temp_C,
         receiver_sensitivity_percent, window_contamination, tilt_angle,
         background_light, measurement_params, sum_of_stuff) = line3.split(" ")
        pulse_length, frequency, pulse_qty, gain, bandwidth, sampling_mhz = decode_measurement_params(measurement_params)
        units = "m" if alarms[5] in ["1","3","5","7","9","B","D","F"] else "f"
        all_the_info[timestamp]["number_cloud_bases"] = number_bases
        all_the_info[timestamp]["warning_level"] = warning_level
        all_the_info[timestamp]["h1"] = float(cbh1) * 0.3048 if units == "f" and cbh1 != "/////" else cbh1
        all_the_info[timestamp]["h2"] = float(cbh2) * 0.3048 if units == "f" and cbh2 != "/////" else cbh2
        all_the_info[timestamp]["h3"] = float(cbh3) * 0.3048 if units == "f" and cbh3 != "/////" else cbh3
        all_the_info[timestamp]["alarms"] = decode_alarms_v(alarms)
        all_the_info[timestamp]["scale"] = scale
        all_the_info[timestamp]["mode"] = mode
        all_the_info[timestamp]["energy"] = pulse_energy_percent
        all_the_info[timestamp]["laser_temp"] = laser_temp_C
        all_the_info[timestamp]["receiver_sensitivity_percent"] = receiver_sensitivity_percent
        all_the_info[timestamp]["window_contamination"] = window_contamination
        all_the_info[timestamp]["total_tilt"] = tilt_angle
        all_the_info[timestamp]["background_light"] = background_light
        all_the_info[timestamp]["measurement_params"] = measurement_params
        all_the_info[timestamp]["backscatter_sum"] = float(sum_of_stuff) / (float(scale)*(10**4))
        all_the_info[timestamp]["bl"] = background_light
        all_the_info[timestamp]["backscatter_lists_raw"] = backscatter_lists
        all_the_info[timestamp]["attenuated_scale"] = scale
        backscatter_profile = decode_backscatter_v("".join(backscatter_lists), attenuated_scale = float(scale))
        all_the_info[timestamp]["backscatter_profile"] = backscatter_profile
        all_the_info[timestamp]["pulse"] = pulse_qty
        resolution = 30  # 30 m resolution from manual
        all_the_info[timestamp]["resolution"] = resolution
        ranges = [ i * 30 for i,_ in enumerate(backscatter_profile) ]  # 30 m resolution from manual
        all_the_info[timestamp]["ranges"] = ranges
        return(all_the_info)
    except StopIteration:
        return(all_the_info)



def read_record(line, fid, all_the_info):
    """
    Read data for Campbell Scientific ceilometer
    """
    try:
        timestamp, ident = line.decode('ascii').split(',')
        all_the_info[timestamp] = {}
        message_number = get_message_number(ident)
        all_the_info[timestamp]['message_number'] = message_number
        if message_number not in ['001','002','003','004']:
            msg = f'Unexpected message_number - {message_number}'
            raise ValueError(msg)
        line2 = next(fid)
        status, warning_alarm, window_transmission, h1, h2, h3, h4, flags = read_line2(line2.strip())
        all_the_info[timestamp]['status'] = status
        all_the_info[timestamp]['warning_alarm'] = warning_alarm
        all_the_info[timestamp]['window_transmission'] = window_transmission
        all_the_info[timestamp]['h1'] = h1
        all_the_info[timestamp]['h2'] = h2
        all_the_info[timestamp]['h3'] = h3
        all_the_info[timestamp]['h4'] = h4
        all_the_info[timestamp]['flags'] = flags
        if message_number in ['003','004']:
            cloud_coverage_line = next(fid)
            # process cloud_coverage_line
            # add processed cloud_coverage_line to all_the_info
        if message_number in ['002','004']:
            backscatter_info_line = next(fid)
            attenuated_scale, resolution, length, energy, laser_temp, total_tilt, bl, pulse, sample_rate, backscatter_sum = read_bs_info(backscatter_info_line.strip())
            ranges = int(resolution.strip('0')) * np.arange(0, int(length))
            backscatter_profile = next(fid).strip()  # removes \r\n
            backscatter_profile = decode_backscatter_cs(backscatter_profile.strip(), attenuated_scale = int(attenuated_scale))
            all_the_info[timestamp]['attenuated_scale'] = attenuated_scale
            all_the_info[timestamp]['resolution'] = resolution
            all_the_info[timestamp]['length'] = length
            all_the_info[timestamp]['energy'] = energy
            all_the_info[timestamp]['laser_temp'] = laser_temp
            all_the_info[timestamp]['total_tilt'] = total_tilt
            all_the_info[timestamp]['bl'] = bl
            all_the_info[timestamp]['pulse'] = pulse
            all_the_info[timestamp]['sample_rate'] = sample_rate
            all_the_info[timestamp]['backscatter_sum'] = backscatter_sum
            all_the_info[timestamp]['ranges'] = ranges
            all_the_info[timestamp]['backscatter_profile'] = backscatter_profile
        checksum = next(fid)
        if len(checksum) != 6 and len(checksum) != 5:
            nextrecord = checksum[5:]
            all_the_info = read_record(nextrecord, fid, all_the_info)
        return all_the_info
    except StopIteration:
        pass


def read_line2(line2):
    status_warning, window_transmission, h1, h2, h3, h4, flags = line2.decode('ascii').split(" ")
    status = status_warning[0]
    warning_alarm = status_warning[1]
    return status, warning_alarm, window_transmission, h1, h2, h3, h4, flags


def read_bs_info(bs_info):
    attenuated_scale, resolution, length, energy, laser_temp, total_tilt, bl, pulse, sample_rate, backscatter_sum = bs_info.decode('ascii').split(" ")
    return attenuated_scale, resolution, length, energy, laser_temp, total_tilt, bl, pulse, sample_rate, backscatter_sum


def decode_backscatter_cs(backscatter_profile, attenuated_scale = 100):
    hex_string_array = np.array([backscatter_profile[i:i+5] for i in range(0, len(backscatter_profile), 5)])
    int_array = np.apply_along_axis(lambda y: [int(i,16) for i in y],0, hex_string_array)
    return((np.where(int_array > (2**19-1), int_array - 2**20, int_array)) * (attenuated_scale/100.0) * 10**-8)


def decode_backscatter_v(backscatter_profile, attenuated_scale = 100):
    hex_string_array = np.array([backscatter_profile[i:i+4] for i in range(0, len(backscatter_profile), 4)])
    int_array = np.apply_along_axis(lambda y: [int(i,16) for i in y],0, hex_string_array)
    return((np.where(int_array > (2**15-1), int_array - 2**16, int_array)) * (attenuated_scale/100.0) * 10**-7)


def get_message_number(ident):
    return ident[7:10]


def decode_measurement_params(measurement_params):
    pulse_length = "Long" if measurement_params[0] == "L" else "Short"
    frequency = "F"
    pulse_qty = 4 ** int(measurement_params[2]) + 1
    gain = "High" if measurement_params[3] == "H" else "Low"
    bandwidth = "Narrow" if measurement_params[4] == "N" else "Wide"
    sampling_mhz = 10 if measurement_params[5] == "1" else 20
    return pulse_length, frequency, pulse_qty, gain, bandwidth, sampling_mhz


def decode_alarms_v(alarm_code):
    """
    Decode alarm string e.g. "FEDCBA98" into meanings
    """
    alarm_dict = {
        1: "Manual blower control",
        2: "High background radiance",
        3: "Tilt angle greater than 45 degrees",
        4: "Manual settings are effective",
        5: "Single sequence mode is on",
        6: "Working from battery",
        7: "Pulling mode is on",
        8: "Units in metres",
        9: "Internal heater is on",
        10: "Blower heater is on",
        11: "Blower is on",
        15: "Blower suspect",
        16: "Receiver optical cross-talk compensation poor",
        17: "Relative Humidity is greater than 85 percent",
        18: "Voltage high or low",
        19: "Internal temperature high or low",
        20: "Laser temperature high or low",
        21: "Laser power low",
        22: "Battery low",
        23: "Window contaminated",
        28: "Voltage failure",
        29: "Receiver failure",
        30: "Laser failure",
        31: "Laser temperature shut off",
    }
    alarm_code_binary = ""
    alarms = []
    for h in alarm_code:
        alarm_code_binary = f"{alarm_code_binary}{bin(int(h, 16))[2:].zfill(4)}"
    alarm_code_binary_rev = alarm_code_binary[::-1]
    for i,c in enumerate(alarm_code_binary_rev):
        if c == "1":
            if i in alarm_dict.keys():
                alarms.append(alarm_dict[i])
            else:
                alarms.append("Unknown alarm")
    return alarms

    


if __name__ == "__main__":
    import sys
    read_file(sys.argv[1])
    """
    csvinfile = sys.argv[1]
    all_the_info_df = read_file(csvinfile)
    backscatter_array = np.stack(all_the_info_df['backscatter_profile'].to_numpy())
    print(backscatter_array)
    print(all_the_info_df)
    """
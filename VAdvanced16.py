"""
VAdvanced16.py - Core Scheduling Engine
=======================================
Multi-wagon simulator — each wagon runs the same simulation
on its assigned station row. Results are interleaved by time.
"""

import math
import pandas as pd
from collections import Counter, defaultdict


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def safe_float(val, default=0.0):
    try:
        x = float(val)
        return default if math.isnan(x) else x
    except (TypeError, ValueError):
        return default


def get_tank_criticality(tank):
    crit = (
        str(
            tank.get("Criticality")
            or tank.get("criticality")
            or tank.get("critical_status", "LOW")
        )
        .strip()
        .upper()
    )
    if crit in ("HIGH", "MEDIUM", "LOW"):
        return crit
    return "LOW"


# ─────────────────────────────────────────────────────────────────────────────
# STATION BUILDING
# ─────────────────────────────────────────────────────────────────────────────
def _build_stations(tanks_df):
    """Build the stations dictionary from tank data including _row field."""
    stations = {}
    for _, row in tanks_df.iterrows():
        try:
            sno = int(row["station_no"])
        except (TypeError, ValueError, KeyError):
            continue

        pno_raw = row.get("Process_NO") or row.get("process_no")
        pname_raw = (
            row.get("process_name")
            or row.get("Process_Name")
            or row.get("Process name")
        )
        active = (pd.notna(pno_raw) and str(pno_raw).strip() not in ("", "nan")) or (
            pd.notna(pname_raw) and str(pname_raw).strip() not in ("", "nan")
        )
        mx = safe_float(row.get("max_dip_time_sec") or row.get("max_dip_time"))
        can_rest_raw = str(row.get("can_rest_in_return_path", "")).strip().lower()

        row_num = int(float(row.get("Row", row.get("row", row.get("Row_Number", 1)))))

        stations[sno] = {
            "name": str(
                row.get("process_name") or row.get("name") or f"Stn {sno}"
            ).strip(),
            "dist": safe_float(row.get("distance_mm") or row.get("distance")),
            "dip": safe_float(row.get("dip_time_sec") or row.get("dip_time")),
            "max_dip": mx if mx > 0 else float("inf"),
            "stype": str(row.get("station_type", "")).strip(),
            "active": active,
            "pno": int(float(pno_raw))
            if (
                active
                and pno_raw is not None
                and str(pno_raw).strip() not in ("", "nan")
            )
            else int(sno),
            "can_rest": can_rest_raw in ("yes", "true", "1"),
            "Criticality": get_tank_criticality(row),
            "_row": row_num,
        }
    return stations


def _parse_wagon_config(config):
    """Parse config dict into a sorted list of wagon entries with station ranges."""
    wagons = []
    if config and isinstance(config, dict) and len(config) > 0:
        for w_name, w_params in config.items():
            w_row = int(w_params.get("row", 1))
            w_no = int(w_params.get("wagon_no", 0))
            if w_no == 0:
                try:
                    w_no = int(w_name.split("_")[1])
                except (IndexError, ValueError):
                    w_no = len(wagons) + 1
            w_min = int(w_params.get("min_stn", w_params.get("minimum_station_no", 0)))
            w_max = int(w_params.get("max_stn", w_params.get("maximum_station_no", 0)))
            wagons.append(
                {
                    "name": w_name,
                    "no": w_no,
                    "row": w_row,
                    "min_stn": w_min,
                    "max_stn": w_max,
                    "params": w_params,
                }
            )
        wagons.sort(key=lambda w: w["no"])
    else:
        wagons.append(
            {
                "name": "Wagon_1",
                "no": 1,
                "row": 1,
                "min_stn": 0,
                "max_stn": 0,
                "params": {
                    "f": 30.0,
                    "sf": 60.0,
                    "lift_time": 12.0,
                    "lower_time": 12.0,
                },
            }
        )
    return wagons


# ─────────────────────────────────────────────────────────────────────────────
# CORE ENGINE
# ─────────────────────────────────────────────────────────────────────────────
def generate_sequence_from_data(
    tanks_data,
    config=None,
    num_loads=10,
    n_flightbars=3,
    project_id="Program 1",
    program_id=1,
    wagon_no=1,
    verbose=False,
    max_cycle_time=None,
    ct_time=None,
    crosstrolley_data=None,
):
    """
    Main entry point. Generates sequence using heuristic simulation.
    Supports multiple wagons — each runs on its station row.
    """
    if isinstance(tanks_data, list):
        tanks_df = pd.DataFrame(tanks_data)
    else:
        tanks_df = tanks_data

    tanks_df.columns = [c.strip() for c in tanks_df.columns]

    stations = _build_stations(tanks_df)
    all_active_snos = sorted(s for s, d in stations.items() if d["active"])
    if not all_active_snos:
        return [["Wagon", "Command", "Value", "AccumulatedTime"]]

    wagon_list = _parse_wagon_config(config)

    if len(wagon_list) <= 1:
        w = wagon_list[0]
        row_snos = sorted(
            s for s in all_active_snos if stations[s].get("_row", 1) == w["row"]
        )
        if not row_snos:
            return [["Wagon", "Command", "Value", "AccumulatedTime"]]

        return _single_wagon_sequence(
            stations=stations,
            active_snos=row_snos,
            wagon_params=w["params"],
            wagon_no=1,
            num_loads=num_loads,
            n_flightbars=n_flightbars,
            project_id=project_id,
            program_id=program_id,
            verbose=verbose,
            fb_offset=0,
        )

    return _multi_wagon_sequence(
        stations=stations,
        all_active_snos=all_active_snos,
        wagon_list=wagon_list,
        num_loads=num_loads,
        n_flightbars=n_flightbars,
        project_id=project_id,
        program_id=program_id,
        verbose=verbose,
    )


def _single_wagon_sequence(
    stations,
    active_snos,
    wagon_params,
    wagon_no,
    num_loads,
    n_flightbars,
    project_id,
    program_id,
    verbose,
    fb_offset=0,
    load_sno=None,
    unload_sno=None,
    initial_clock=0.0,
):
    """
    Core simulation for one wagon on its station set.
    Same algorithm as the original single-wagon engine.
    Returns [headers, row1, row2, ...].
    """
    FAST_SPD = safe_float(wagon_params.get("f", 0)) * 1000 / 60
    SUPER_SPD = safe_float(wagon_params.get("sf", 0)) * 1000 / 60
    LIFT_T = safe_float(wagon_params.get("lift_time", 0))
    LOWER_T = safe_float(wagon_params.get("lower_time", 0))

    pno_count = Counter(stations[s]["pno"] for s in active_snos)
    dup_pnos = {pno for pno, cnt in pno_count.items() if cnt > 1}
    alt_tanks = [s for s in active_snos if stations[s]["pno"] in dup_pnos]

    LOAD_SNO = load_sno if load_sno is not None else active_snos[0]
    UNLOAD_SNO = unload_sno if unload_sno is not None else active_snos[-1]

    def travel_t(from_sno, to_sno, loaded=True):
        dist = abs(stations[to_sno]["dist"] - stations[from_sno]["dist"])
        spd = FAST_SPD if loaded else SUPER_SPD
        if spd <= 0:
            return 0.0
        return dist / spd + LIFT_T + LOWER_T

    # Alt-Tank Dip Compensation
    pno_to_alts = {}
    for s in alt_tanks:
        pno_to_alts.setdefault(stations[s]["pno"], []).append(s)

    alt_tank_T_ref = {}
    alt_tank_T_next = {}
    process_cycle_bottlenecks = []

    for pno, tank_list in pno_to_alts.items():
        last_alt_idx = max(active_snos.index(z) for z in tank_list)
        next_s = (
            active_snos[last_alt_idx + 1]
            if last_alt_idx + 1 < len(active_snos)
            else None
        )
        t_next_max = 0
        for t_sno in tank_list:
            tt = travel_t(t_sno, next_s, loaded=True) if next_s else 0.0
            alt_tank_T_next[t_sno] = tt
            t_next_max = max(t_next_max, tt)
        T_ref = stations[tank_list[0]]["dip"] + t_next_max
        for t_sno in tank_list:
            alt_tank_T_ref[t_sno] = T_ref
        process_cycle_bottlenecks.append(T_ref / len(tank_list))

    for sno in active_snos:
        if sno not in alt_tanks:
            idx = active_snos.index(sno)
            next_s = active_snos[idx + 1] if idx + 1 < len(active_snos) else None
            tt = travel_t(sno, next_s, loaded=True) if next_s else 0.0
            process_cycle_bottlenecks.append(stations[sno]["dip"] + tt)

    uniform_dips = {sno: d["dip"] for sno, d in stations.items()}
    for sno in active_snos:
        if sno in alt_tanks:
            idx = active_snos.index(sno)
            next_s = active_snos[idx + 1] if idx + 1 < len(active_snos) else None
            tt = travel_t(sno, next_s, loaded=True) if next_s else 0.0
            uniform_dips[sno] = alt_tank_T_ref[sno] - tt

    def effective_ready_dip(sno):
        t = uniform_dips.get(sno, stations[sno]["dip"])
        mx = stations[sno]["max_dip"]
        return t if mx == float("inf") else min(t, mx)

    rest_stations = sorted(
        [s for s, d in stations.items() if d["can_rest"]],
        key=lambda s: stations[s]["dist"],
    )
    fb_pool = list(range(1 + fb_offset, n_flightbars + 1 + fb_offset))
    fb_assignment = {}
    empty_fbs = {}
    zp_toggle = 0

    def find_park_station(from_sno):
        d_from = stations[from_sno]["dist"]
        d_load = stations[LOAD_SNO]["dist"]
        lo, hi = min(d_from, d_load), max(d_from, d_load)
        candidates = [s for s in rest_stations if lo < stations[s]["dist"] < hi]
        if not candidates:
            return None
        return min(candidates, key=lambda s: abs(stations[s]["dist"] - d_load))

    def peek_dest(from_sno):
        idx = active_snos.index(from_sno)
        if idx + 1 >= len(active_snos):
            return None
        nxt = active_snos[idx + 1]
        if from_sno in alt_tanks:
            pno = stations[from_sno]["pno"]
            group = [s for s in alt_tanks if stations[s]["pno"] == pno]
            last_alt_idx = max(active_snos.index(z) for z in group)
            return (
                active_snos[last_alt_idx + 1]
                if last_alt_idx + 1 < len(active_snos)
                else None
            )
        if nxt in alt_tanks:
            pno = stations[nxt]["pno"]
            group = sorted([s for s in alt_tanks if stations[s]["pno"] == pno])
            return group[zp_toggle % len(group)]
        return nxt

    def consume_dest(from_sno):
        nonlocal zp_toggle
        dest = peek_dest(from_sno)
        if dest in alt_tanks:
            zp_toggle += 1
        return dest

    seq_rows = []
    inst_no = 0

    def add_seq(instruction, value, load_no=0, fb_id=None, travel_time=0.0):
        nonlocal inst_no
        inst_no += 1
        seq_rows.append(
            {
                "PROJECT ID": project_id,
                "Program ID": program_id,
                "Wagon": wagon_no,
                "Step No": inst_no,
                "Command": instruction,
                "Value": value,
                "LoadID": int(load_no) if str(load_no).isdigit() else load_no,
                "FlightBar": f"FB{fb_id}" if fb_id is not None else "",
                "AccumulatedTime": round(acc_time, 1),
                "TravelTime": round(travel_time, 1),
                "WaitTime": 0.0,
                "CollisionFlag": "NORMAL",
            }
        )

    N_WARMUP = n_flightbars
    TOTAL_SIM_LOADS = N_WARMUP + num_loads + N_WARMUP

    def _make_lid(idx):
        if idx < N_WARMUP:
            return 900 + idx + 1
        if idx < N_WARMUP + num_loads:
            return idx - N_WARMUP + 1
        return 100 + (idx - N_WARMUP - num_loads + 1)

    tank_contents = {}
    clock = initial_clock
    acc_time = initial_clock
    wagon_pos = LOAD_SNO
    next_load_idx = 0
    unloaded_count = 0

    def _try_seed():
        nonlocal next_load_idx
        if (
            LOAD_SNO not in tank_contents
            and fb_pool
            and next_load_idx < TOTAL_SIM_LOADS
        ):
            new_fb = fb_pool.pop(0)
            new_lid = _make_lid(next_load_idx)
            fb_assignment[new_lid] = new_fb
            tank_contents[LOAD_SNO] = {
                "load_id": new_lid,
                "entry_time": clock,
                "fb_id": new_fb,
            }
            next_load_idx += 1

    _try_seed()

    for _iteration in range(100_000):
        if unloaded_count >= TOTAL_SIM_LOADS and not empty_fbs:
            break

        # Find best LOADED move
        best_sno = None
        best_score = (float("inf"), float("inf"))
        for sno in sorted(tank_contents.keys(), reverse=True):
            dest = peek_dest(sno)
            if dest is None or (dest != UNLOAD_SNO and dest in tank_contents):
                continue
            arrive = clock + travel_t(wagon_pos, sno, loaded=False)
            ready = tank_contents[sno]["entry_time"] + effective_ready_dip(sno)
            pickup = max(arrive, ready)
            end_t = pickup + travel_t(sno, dest, loaded=True)

            chain_free_t = end_t
            curr_chk = dest
            while curr_chk and curr_chk != UNLOAD_SNO:
                if curr_chk not in stations:
                    break
                if (
                    stations[curr_chk]["max_dip"] != float("inf")
                    and (stations[curr_chk]["max_dip"] - stations[curr_chk]["dip"])
                    <= 60
                ):
                    chain_free_t += stations[curr_chk]["dip"] + 30
                    curr_chk += 1
                    while curr_chk not in stations and curr_chk < UNLOAD_SNO:
                        curr_chk += 1
                else:
                    break

            violations = 0.0
            for o_sno, o_c in tank_contents.items():
                if o_sno == sno:
                    continue
                if stations[o_sno]["max_dip"] == float("inf"):
                    continue
                deadline = o_c["entry_time"] + stations[o_sno]["max_dip"]
                if end_t + travel_t(dest, o_sno, loaded=False) > deadline:
                    violations += 1000
                if chain_free_t > deadline:
                    violations += 500

            score = (violations, pickup)
            if score < best_score:
                best_score = score
                best_sno = sno

        # Find best EMPTY return
        best_empty_sno = None
        best_empty_score = (float("inf"), float("inf"))
        for sno, fb_id in empty_fbs.items():
            arrive = clock + travel_t(wagon_pos, sno, loaded=False)
            end_t = arrive + travel_t(sno, LOAD_SNO, loaded=True)
            violations = 0.0
            for o_sno, o_c in tank_contents.items():
                if stations[o_sno]["max_dip"] == float("inf"):
                    continue
                deadline = o_c["entry_time"] + stations[o_sno]["max_dip"]
                if end_t + travel_t(LOAD_SNO, o_sno, loaded=False) > deadline:
                    violations += 1000
            score = (violations, arrive)
            if score < best_empty_score:
                best_empty_score = score
                best_empty_sno = sno

        if best_sno is None and best_empty_sno is None:
            if tank_contents:
                clock = (
                    max(
                        clock,
                        min(
                            v["entry_time"] + effective_ready_dip(k)
                            for k, v in tank_contents.items()
                        ),
                    )
                    + 0.1
                )
            else:
                clock += 1.0
            continue

        loading_stalled = (
            LOAD_SNO not in tank_contents
            and not fb_pool
            and empty_fbs
            and next_load_idx < TOTAL_SIM_LOADS
        )
        do_empty = (
            best_sno is None or (loading_stalled and best_empty_score <= best_score)
        ) and best_empty_sno is not None

        if do_empty:
            e_sno = best_empty_sno
            fb_id = empty_fbs.pop(e_sno)
            tt = travel_t(wagon_pos, e_sno, loaded=False)
            acc_time += tt
            clock += tt
            wagon_pos = e_sno
            add_seq("Get from", e_sno, "", fb_id, travel_time=tt)
            park_sno = (
                find_park_station(e_sno)
                if best_sno
                and (
                    tank_contents[best_sno]["entry_time"]
                    + effective_ready_dip(best_sno)
                )
                < (clock + travel_t(e_sno, LOAD_SNO, loaded=True))
                else None
            )
            if park_sno:
                tt = travel_t(e_sno, park_sno, loaded=True)
                acc_time += tt
                clock += tt
                wagon_pos = park_sno
                add_seq("Put on", park_sno, "", fb_id, travel_time=tt)
                empty_fbs[park_sno] = fb_id
            else:
                tt = travel_t(e_sno, LOAD_SNO, loaded=True)
                acc_time += tt
                clock += tt
                wagon_pos = LOAD_SNO
                add_seq("Put on", LOAD_SNO, "", fb_id, travel_time=tt)
                fb_pool.append(fb_id)
                _try_seed()
        else:
            content = tank_contents[best_sno]
            lid, fbid = content["load_id"], content["fb_id"]
            arrive = clock + travel_t(wagon_pos, best_sno, loaded=False)
            ready = content["entry_time"] + effective_ready_dip(best_sno)
            wait = max(0.0, ready - arrive)
            if wait > 0.1:
                acc_time += wait
                add_seq("Wait for sec", round(wait), lid, fbid)
            clock = max(arrive, ready)
            get_tt = travel_t(wagon_pos, best_sno, loaded=False)
            acc_time += get_tt
            add_seq("Get from", best_sno, lid, fbid, travel_time=get_tt)
            dest = consume_dest(best_sno)
            tt = travel_t(best_sno, dest, loaded=True)
            acc_time += tt
            clock += tt
            add_seq("Put on", dest, lid, fbid, travel_time=tt)
            del tank_contents[best_sno]
            wagon_pos = dest
            if dest == UNLOAD_SNO:
                unloaded_count += 1
                empty_fbs[UNLOAD_SNO] = fbid
            else:
                tank_contents[dest] = {
                    "load_id": lid,
                    "entry_time": clock,
                    "fb_id": fbid,
                }
            _try_seed()

    if not seq_rows:
        return []
    headers = list(seq_rows[0].keys())
    result = [headers]
    for r in seq_rows:
        result.append([r[h] for h in headers])
    return result


def _multi_wagon_sequence(
    stations,
    all_active_snos,
    wagon_list,
    num_loads,
    n_flightbars,
    project_id,
    program_id,
    verbose,
):
    """Run simulation per wagon on its station range, with handover support."""
    num_wagons = len(wagon_list)
    base_loads = num_loads // num_wagons
    remainder = num_loads % num_wagons

    # ── Detect handovers from overlapping station ranges ──
    handovers = {}
    for i in range(num_wagons - 1):
        r1 = set(range(wagon_list[i]["min_stn"], wagon_list[i]["max_stn"] + 1))
        r2 = set(range(wagon_list[i + 1]["min_stn"], wagon_list[i + 1]["max_stn"] + 1))
        overlap = r1 & r2
        if overlap:
            handovers[i] = max(overlap)

    sequences = []
    prev_end_time = 0.0

    for w_idx, w in enumerate(wagon_list):
        min_stn = w.get("min_stn", 0)
        max_stn = w.get("max_stn", 0)

        if min_stn == 0 and max_stn == 0:
            eff_min, eff_max = 1, max(all_active_snos)
        else:
            eff_min, eff_max = min_stn, max_stn

        if w_idx > 0 and (w_idx - 1) in handovers:
            eff_min = handovers[w_idx - 1]
        if w_idx in handovers:
            eff_max = handovers[w_idx]

        row_snos = sorted(s for s in all_active_snos if eff_min <= s <= eff_max)
        if not row_snos:
            if verbose:
                print(
                    f"Warning: No active stations in range [{eff_min},{eff_max}] for {w['name']}"
                )
            continue

        loads_this = base_loads + (1 if w_idx < remainder else 0)
        fb_offset = w_idx * n_flightbars

        unload_sno_override = handovers.get(w_idx)
        load_sno_override = handovers.get(w_idx - 1)
        if load_sno_override is not None and load_sno_override not in row_snos:
            load_sno_override = None
        if unload_sno_override is not None and unload_sno_override not in row_snos:
            unload_sno_override = None

        seq = _single_wagon_sequence(
            stations=stations,
            active_snos=row_snos,
            wagon_params=w["params"],
            wagon_no=w["no"],
            num_loads=loads_this,
            n_flightbars=n_flightbars,
            project_id=project_id,
            program_id=program_id,
            verbose=verbose,
            fb_offset=fb_offset,
            load_sno=load_sno_override,
            unload_sno=unload_sno_override,
            initial_clock=prev_end_time,
        )
        if seq and len(seq) > 1:
            acc_idx = seq[0].index("AccumulatedTime")
            last_time = float(seq[-1][acc_idx])
            prev_end_time = last_time
            sequences.append(seq)

    if not sequences:
        return [["Wagon", "Command", "Value", "AccumulatedTime"]]

    return _interleave_sequences(sequences)


def _interleave_sequences(sequences):
    """Merge multiple sequences interleaved by AccumulatedTime."""
    if len(sequences) == 1:
        return sequences[0]

    headers = sequences[0][0]
    all_rows = []
    for seq in sequences:
        all_rows.extend(seq[1:])

    acc_idx = headers.index("AccumulatedTime")
    all_rows.sort(key=lambda r: float(r[acc_idx]))

    step_idx = headers.index("Step No")
    for i, row in enumerate(all_rows):
        row[step_idx] = i + 1

    return [headers] + all_rows


# ─────────────────────────────────────────────────────────────────────────────
# ANALYTICS
# ─────────────────────────────────────────────────────────────────────────────
def calculate_actual_dip_times(tanks, sequence_data, max_cycle_time=600.0):
    if not sequence_data or len(sequence_data) < 2:
        return []
    headers = sequence_data[0]
    rows = sequence_data[1:]

    col_cmd = headers.index("Command")
    col_stn = headers.index("Value")
    col_acc = headers.index("AccumulatedTime")
    col_load = headers.index("LoadID")
    col_fb = headers.index("FlightBar")

    stn_events = defaultdict(list)
    for r in rows:
        cmd = str(r[col_cmd]).upper()
        if "PUT ON" in cmd:
            stn_events[(r[col_stn], r[col_load])].append(
                {"type": "IN", "time": float(r[col_acc]), "fb": r[col_fb]}
            )
        elif "GET FROM" in cmd:
            stn_events[(r[col_stn], r[col_load])].append(
                {"type": "OUT", "time": float(r[col_acc])}
            )

    st_meta = {int(t["station_no"]): t for t in tanks}

    dip_results = []
    for (sno, lid), events in stn_events.items():
        ins = [e for e in events if e["type"] == "IN"]
        outs = [e for e in events if e["type"] == "OUT"]
        if ins and outs:
            entry_t = ins[0]["time"]
            exit_t = outs[0]["time"]
            actual = exit_t - entry_t
            meta = st_meta.get(int(sno), {})
            target = float(meta.get("dip_time_sec") or meta.get("dip_time") or 0)
            mn = float(meta.get("min_dip_time_sec") or target - 2)
            mx = float(meta.get("max_dip_time_sec") or target + 2)
            status = "✅ PASS" if mn <= actual <= mx else "❌ FAIL"
            if target == 0:
                status = "⬜ N/A"
            dip_results.append(
                {
                    "Station No": sno,
                    "Station Name": meta.get("process_name")
                    or meta.get("name")
                    or f"Stn {sno}",
                    "DipIn Time": entry_t,
                    "DipOut Time": exit_t,
                    "Actual Dip": actual,
                    "Target Dip": target,
                    "Min Dip (s)": mn,
                    "Max Dip (s)": mx,
                    "Variance": f"{actual - target:+.1f}s",
                    "Status": status,
                    "FlightBar": ins[0]["fb"].replace("FB", ""),
                    "LoadID": lid,
                }
            )

    dip_results.sort(
        key=lambda x: (
            float(x["LoadID"]) if str(x["LoadID"]).isdigit() else 0,
            x["DipIn Time"],
        )
    )
    return dip_results


def load_wagon_config(path="data/wagon_config.csv"):
    return {}

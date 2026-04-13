import networkx as nx
import pandas as pd
import math

try:
    from ortools.sat.python import cp_model
    ORTOOLS_AVAILABLE = True
except ImportError:
    ORTOOLS_AVAILABLE = False

def solve_with_ortools(dates, rooms, shifts, faculties, staffData, req_fac=2, req_stf=1):
    if not ORTOOLS_AVAILABLE:
        return None
        
    model = cp_model.CpModel()
    
    x_fac = {}
    x_stf = {}
    
    # Create variables
    for f_id in faculties:
        for d in dates:
            for s in shifts:
                for r in rooms:
                    x_fac[(f_id, d, s, r)] = model.NewBoolVar(f"F_{f_id}_{d}_{s}_{r}")
                    
    for s_id in staffData:
        for d in dates:
            for s in shifts:
                for r in rooms:
                    x_stf[(s_id, d, s, r)] = model.NewBoolVar(f"S_{s_id}_{d}_{s}_{r}")
                    
    # 1. Capacity per room
    for d in dates:
        for s in shifts:
            for r in rooms:
                model.Add(sum(x_fac[(f_id, d, s, r)] for f_id in faculties) == req_fac)
                model.Add(sum(x_stf[(s_id, d, s, r)] for s_id in staffData) == req_stf)

    # 2. At most 1 room per person per shift
    for f_id in faculties:
        for d in dates:
            for s in shifts:
                model.Add(sum(x_fac[(f_id, d, s, r)] for r in rooms) <= 1)
                
    for s_id in staffData:
        for d in dates:
            for s in shifts:
                model.Add(sum(x_stf[(s_id, d, s, r)] for r in rooms) <= 1)
                
    # 3. Emergency Exclusions (Hard constraint)
    for f_id, info in faculties.items():
        excl = info.get("emergency_shifts", [])
        for d in dates:
            for s in shifts:
                if f"{d}-{s}" in excl:
                    for r in rooms:
                        model.Add(x_fac[(f_id, d, s, r)] == 0)
                        
    for s_id, info in staffData.items():
        excl = info.get("emergency_shifts", [])
        for d in dates:
            for s in shifts:
                if f"{d}-{s}" in excl:
                    for r in rooms:
                        model.Add(x_stf[(s_id, d, s, r)] == 0)

    # Calculate individual workloads
    workload_fac = {}
    for f_id in faculties:
        workload_fac[f_id] = sum(x_fac[(f_id, d, s, r)] for d in dates for s in shifts for r in rooms)
        
    workload_stf = {}
    for s_id in staffData:
        workload_stf[s_id] = sum(x_stf[(s_id, d, s, r)] for d in dates for s in shifts for r in rooms)
        
    total_shifts_count = len(dates) * len(shifts) * len(rooms)
    max_fac_workload = model.NewIntVar(0, total_shifts_count, "max_fac_workload")
    min_fac_workload = model.NewIntVar(0, total_shifts_count, "min_fac_workload")
    max_stf_workload = model.NewIntVar(0, total_shifts_count, "max_stf_workload")
    min_stf_workload = model.NewIntVar(0, total_shifts_count, "min_stf_workload")
    
    if faculties:
        for f_id in faculties:
            model.Add(workload_fac[f_id] <= max_fac_workload)
            model.Add(workload_fac[f_id] >= min_fac_workload)
    else:
        model.Add(max_fac_workload == 0)
        model.Add(min_fac_workload == 0)
        
    if staffData:
        for s_id in staffData:
            model.Add(workload_stf[s_id] <= max_stf_workload)
            model.Add(workload_stf[s_id] >= min_stf_workload)
    else:
        model.Add(max_stf_workload == 0)
        model.Add(min_stf_workload == 0)

    # 4. Gaps (Penalty for working multiple shifts a day)
    consecutive_penalties = []
    for f_id in faculties:
        for d in dates:
            shifts_today = sum(x_fac[(f_id, d, s, r)] for s in shifts for r in rooms)
            double_shift = model.NewBoolVar(f"F_ds_{f_id}_{d}")
            model.Add(shifts_today - 1 <= double_shift)
            consecutive_penalties.append(double_shift)
            
    for s_id in staffData:
        for d in dates:
            shifts_today = sum(x_stf[(s_id, d, s, r)] for s in shifts for r in rooms)
            double_shift = model.NewBoolVar(f"S_ds_{s_id}_{d}")
            model.Add(shifts_today - 1 <= double_shift)
            consecutive_penalties.append(double_shift)
            
    # 5. Priority bonuses
    priority_bonuses = []
    for f_id, info in faculties.items():
        for d in info.get("priority_dates", []):
            if d in dates:
                assigned_on_d = sum(x_fac[(f_id, d, s, r)] for s in shifts for r in rooms)
                priority_bonuses.append(assigned_on_d)
                
    for s_id, info in staffData.items():
        for d in info.get("priority_dates", []):
            if d in dates:
                assigned_on_d = sum(x_stf[(s_id, d, s, r)] for s in shifts for r in rooms)
                priority_bonuses.append(assigned_on_d)

    # Minimization Objective
    # 1. Minimize max workload (important)
    # 2. Minimize difference between max and min workload (fairness)
    # 3. Penalize double shifts (Gaps requirement)
    # 4. Reward priority assignments
    obj_terms = []
    obj_terms.append(max_fac_workload * 50)
    obj_terms.append((max_fac_workload - min_fac_workload) * 200)
    obj_terms.append(max_stf_workload * 50)
    obj_terms.append((max_stf_workload - min_stf_workload) * 200)
    
    for p in consecutive_penalties:
        obj_terms.append(p * 100)
    for b in priority_bonuses:
        obj_terms.append(b * -20)
        
    model.Minimize(sum(obj_terms))
    
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    status = solver.Solve(model)
    
    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
        results = []
        for d in dates:
            for s in shifts:
                for r in rooms:
                    assigned_f = []
                    for f_id in faculties:
                        if solver.Value(x_fac[(f_id, d, s, r)]) == 1:
                            assigned_f.append(f_id)
                    assigned_s = []
                    for s_id in staffData:
                        if solver.Value(x_stf[(s_id, d, s, r)]) == 1:
                            assigned_s.append(s_id)
                            
                    results.append({
                        "Date": d, "Shift": s, "Room": r,
                        "Faculty_1": assigned_f[0] if len(assigned_f) > 0 else "---",
                        "Faculty_2": assigned_f[1] if len(assigned_f) > 1 else "---",
                        "Staff": assigned_s[0] if len(assigned_s) > 0 else "---"
                    })
        total_req = len(dates) * len(shifts) * len(rooms) * (req_fac + req_stf)
        return {"results": results, "flow": total_req, "total": total_req}
    else:
        return None

def formal_scheduler():
    # --- HEADER ---
    print("\n" + "╔" + "═"*68 + "╗")
    print("║" + " "*21 + "EXAM ADMINISTRATION SYSTEM" + " "*21 + "║")
    print("║" + " "*19 + "Invigilation Deployment Module" + " "*19 + "║")
    print("╚" + "═"*68 + "╝")

    try:
        # --- 1. SYSTEM CONFIGURATION ---
        print("\n[SECTION 1: CONFIGURATION]")
        m_count = int(input("  > Total Faculty Members (M)      : "))
        p_count = int(input("  > Total Staff Members (P)        : "))
        n_count = int(input("  > Total Examination Rooms (N)    : "))
        k_count = int(input("  > Total Examination Dates (K)    : "))
        
        dates = [f"D{i+1}" for i in range(k_count)]
        rooms = [f"R{i+1}" for i in range(n_count)]
        shifts = ["Morning", "Afternoon"]
        
        # --- 2. FACULTY PREFERENCES ---
        faculties = {}
        print("\n[SECTION 2: FACULTY PREFERENCES]")
        for i in range(m_count):
            f_id = f"F{i+1}"
            print(f"  [{f_id}] Priority Dates (e.g. D1,D3): ", end="")
            p_list = input()
            print(f"  [{f_id}] Emergency Exclusions (e.g. D1-Morning): ", end="")
            ex_list = input()
            faculties[f_id] = {
                "priority_dates": [x.strip() for x in p_list.split(",") if x.strip()],
                "emergency_shifts": [x.strip() for x in ex_list.split(",") if x.strip()]
            }

        # --- 3. STAFF PREFERENCES ---
        staff_data = {}
        print("\n[SECTION 3: STAFF PREFERENCES]")
        for i in range(p_count):
            s_id = f"S{i+1}"
            print(f"  [{s_id}] Priority Dates (e.g. D2,D4): ", end="")
            p_list = input()
            print(f"  [{s_id}] Emergency Exclusions (e.g. D3-Afternoon): ", end="")
            ex_list = input()
            staff_data[s_id] = {
                "priority_dates": [x.strip() for x in p_list.split(",") if x.strip()],
                "emergency_shifts": [x.strip() for x in ex_list.split(",") if x.strip()]
            }
            
    except ValueError:
        print("\n[ERROR] Inputs must be integers. Please restart.")
        return

    G = nx.DiGraph()
    source, sink = "SOURCE", "SINK"

    # --- 4. CAPACITY LIMITS & WORKLOAD DISTRIBUTION ---
    # We use a soft-distribution network by assigning increasing costs for each additional shift.
    # This ensures that if more candidates are available, the workload is distributed evenly.
    total_shifts = len(dates) * len(shifts)

    for f_id in faculties:
        for w_idx in range(1, total_shifts + 1):
            w_node = f"{f_id}_W_{w_idx}"
            G.add_edge(source, w_node, capacity=1, weight=(w_idx - 1) * 150)
            G.add_edge(w_node, f_id, capacity=1, weight=0)
            
    for s_id in staff_data:
        for w_idx in range(1, total_shifts + 1):
            w_node = f"{s_id}_W_{w_idx}"
            G.add_edge(source, w_node, capacity=1, weight=(w_idx - 1) * 150)
            G.add_edge(w_node, s_id, capacity=1, weight=0)

    # --- 5. THE GRAPH LOGIC FUNCTION ---
    def add_personnel_edges(person_id, person_info, req_prefix):
        for d in dates:
            date_node = f"{person_id}_{d}"
            # Capacity 2 allows the person to work full days if the room is empty
            G.add_edge(person_id, date_node, capacity=2, weight=0)

            for s in shifts:
                shift_id = f"{d}-{s}"
                shift_node = f"{person_id}_{shift_id}"
                
                # Assign Costs
                if shift_id in person_info["emergency_shifts"]:
                    cost = 5000  # Extreme penalty
                elif d in person_info["priority_dates"]:
                    cost = person_info["priority_dates"].index(d) * 10
                else:
                    cost = 200   # Auto-draft penalty
                
                G.add_edge(date_node, shift_node, capacity=1, weight=cost)
                
                # Connect to specific Room Requirements
                for r in rooms:
                    req_node = f"{req_prefix}_REQ_{d}_{s}_{r}"
                    G.add_edge(shift_node, req_node, capacity=1, weight=0)

    # Apply the logic loops
    for f_id, info in faculties.items():
        add_personnel_edges(f_id, info, "F")
    for s_id, info in staff_data.items():
        add_personnel_edges(s_id, info, "S")

    # Final requirement edges to Sink
    for d in dates:
        for s in shifts:
            for r in rooms:
                G.add_edge(f"F_REQ_{d}_{s}_{r}", sink, capacity=2, weight=0)
                G.add_edge(f"S_REQ_{d}_{s}_{r}", sink, capacity=1, weight=0)

    # --- 6. SOLVING ---
    print("\n[STATUS] Computational Engine Active. Optimizing deployment...")
    
    cp_solution = solve_with_ortools(dates, rooms, shifts, faculties, staff_data)
    
    if cp_solution:
        print("[OR-TOOLS] Solved with advanced constraint programming for gaps and workload management!")
        results = cp_solution["results"]
        current_flow = cp_solution["flow"]
        total_req = cp_solution["total"]
    else:
        print("[FALLBACK] Using standard NetworkX Engine (possibly due to infeasibility)...")
        try:
            flow_dict = nx.max_flow_min_cost(G, source, sink)
            total_req = len(dates) * len(shifts) * len(rooms) * 3
            current_flow = nx.maximum_flow(G, source, sink)[0]
        except Exception as e:
            print(f"[ERROR] Logic Error: {e}")
            return
    
        # --- 7. RESULTS ---
        results = []
        for d in dates:
            for s in shifts:
                for r in rooms:
                    f_req = f"F_REQ_{d}_{s}_{r}"
                    s_req = f"S_REQ_{d}_{s}_{r}"
                    
                    # Check for Faculty Assignments
                    assigned_f = []
                    for f_id in faculties:
                        shift_node = f"{f_id}_{d}-{s}"
                        if flow_dict.get(shift_node, {}).get(f_req, 0) > 0:
                            assigned_f.append(f_id)
                    
                    # Check for Staff Assignments
                    assigned_s = []
                    for s_id in staff_data:
                        shift_node = f"{s_id}_{d}-{s}"
                        if flow_dict.get(shift_node, {}).get(s_req, 0) > 0:
                            assigned_s.append(s_id)
                    
                    results.append({
                        "Date": d, "Shift": s, "Room": r,
                        "Faculty_1": assigned_f[0] if len(assigned_f) > 0 else "---",
                        "Faculty_2": assigned_f[1] if len(assigned_f) > 1 else "---",
                        "Staff": assigned_s[0] if len(assigned_s) > 0 else "---"
                    })

    # --- DISPLAY ---
    df = pd.DataFrame(results)
    pd.set_option('display.max_rows', None)
    pd.set_option('display.width', 1000)
    pd.set_option('display.colheader_justify', 'center')

    print("\n" + "═"*80)
    print(" " * 24 + "COMPLETE INVIGILATION DEPLOYMENT CHART")
    print("═"*80)
    print(df.to_string(index=False))
    print("═"*80)

    if current_flow < total_req:
        print(f"[!] Warning: Not enough supply. {int(total_req - current_flow)} spots empty.")
    else:
        print("[✔] Deployment Successful. All positions filled.")
    print("\n[INFO] Task Finished.\n")

def formal_scheduler_api(m_count, p_count, n_count, k_count, facultyData, staffData, dates_list=None):
    """
    API-friendly version of formal_scheduler that returns data instead of printing.
    
    Args:
        m_count: Number of faculty members
        p_count: Number of staff members
        n_count: Number of examination rooms
        k_count: Number of examination dates
        facultyData: Dict with faculty info {F1: {name, priority_dates, emergency_shifts}, ...}
        staffData: Dict with staff info {S1: {name, priority_dates, emergency_shifts}, ...}
        dates_list: List of actual dates (format: YYYY-MM-DD). If None, generates D1, D2, etc.
    
    Returns:
        tuple: (results_list, status_dict)
    """
    # Use provided dates or generate default ones
    if dates_list:
        dates = dates_list
    else:
        dates = [f"D{i+1}" for i in range(k_count)]
    
    rooms = [f"R{i+1}" for i in range(n_count)]
    shifts = ["Morning", "Afternoon"]
    
    # Build graph
    G = nx.DiGraph()
    source, sink = "SOURCE", "SINK"
    
    # --- 4. CAPACITY LIMITS & WORKLOAD DISTRIBUTION ---
    # We use a soft-distribution network by assigning increasing costs for each additional shift.
    # This ensures that if more candidates are available, the workload is distributed evenly among staffs and faculties.
    total_shifts = len(dates) * len(shifts)
    
    faculties = {}
    for i in range(m_count):
        f_id = f"F{i+1}"
        faculties[f_id] = facultyData.get(f_id, {
            "name": f"Faculty {i+1}",
            "priority_dates": [],
            "emergency_shifts": []
        })
        for w_idx in range(1, total_shifts + 1):
            w_node = f"{f_id}_W_{w_idx}"
            G.add_edge(source, w_node, capacity=1, weight=(w_idx - 1) * 150)
            G.add_edge(w_node, f_id, capacity=1, weight=0)
    
    for i in range(p_count):
        s_id = f"S{i+1}"
        if s_id not in staffData:
            staffData[s_id] = {
                "name": f"Staff {i+1}",
                "priority_dates": [],
                "emergency_shifts": []
            }
        for w_idx in range(1, total_shifts + 1):
            w_node = f"{s_id}_W_{w_idx}"
            G.add_edge(source, w_node, capacity=1, weight=(w_idx - 1) * 150)
            G.add_edge(w_node, s_id, capacity=1, weight=0)
    
    # --- 5. THE GRAPH LOGIC FUNCTION ---
    def add_personnel_edges(person_id, person_info, req_prefix):
        for d in dates:
            date_node = f"{person_id}_{d}"
            G.add_edge(person_id, date_node, capacity=2, weight=0)
            
            for s in shifts:
                shift_id = f"{d}-{s}"
                shift_node = f"{person_id}_{shift_id}"
                
                # Assign Costs
                if shift_id in person_info.get("emergency_shifts", []):
                    cost = 5000
                elif d in person_info.get("priority_dates", []):
                    cost = person_info["priority_dates"].index(d) * 10
                else:
                    cost = 200
                
                G.add_edge(date_node, shift_node, capacity=1, weight=cost)
                
                for r in rooms:
                    req_node = f"{req_prefix}_REQ_{d}_{s}_{r}"
                    G.add_edge(shift_node, req_node, capacity=1, weight=0)
    
    # Apply the logic
    for f_id, info in faculties.items():
        add_personnel_edges(f_id, info, "F")
    for s_id, info in staffData.items():
        add_personnel_edges(s_id, info, "S")
    
    # Final requirement edges to Sink
    for d in dates:
        for s in shifts:
            for r in rooms:
                G.add_edge(f"F_REQ_{d}_{s}_{r}", sink, capacity=2, weight=0)
                G.add_edge(f"S_REQ_{d}_{s}_{r}", sink, capacity=1, weight=0)
    
    # --- 6. SOLVING ---
    cp_solution = solve_with_ortools(dates, rooms, shifts, faculties, staffData)
    if cp_solution:
        results = cp_solution["results"]
        
        # Replace the f_id with faculty names and s_id with staff names
        for row in results:
            if row["Faculty_1"] != "---": row["Faculty_1"] = faculties[row["Faculty_1"]].get("name", row["Faculty_1"])
            if row["Faculty_2"] != "---": row["Faculty_2"] = faculties[row["Faculty_2"]].get("name", row["Faculty_2"])
            if row["Staff"] != "---": row["Staff"] = staffData[row["Staff"]].get("name", row["Staff"])
            
        current_flow = cp_solution["flow"]
        total_req = cp_solution["total"]
    else:
        try:
            flow_dict = nx.max_flow_min_cost(G, source, sink)
            total_req = len(dates) * len(shifts) * len(rooms) * 3
            current_flow = nx.maximum_flow(G, source, sink)[0]
        except Exception as e:
            return [], {"error": f"Logic Error: {e}", "success": False}
        
        # --- 7. RESULTS ---
        results = []
        for d in dates:
            for s in shifts:
                for r in rooms:
                    f_req = f"F_REQ_{d}_{s}_{r}"
                    s_req = f"S_REQ_{d}_{s}_{r}"
                    
                    assigned_f = []
                    for f_id in faculties:
                        shift_node = f"{f_id}_{d}-{s}"
                        if flow_dict.get(shift_node, {}).get(f_req, 0) > 0:
                            # Use faculty name if available
                            faculty_name = faculties[f_id].get("name", f_id)
                            assigned_f.append(faculty_name)
                    
                    assigned_s = []
                    for s_id in staffData:
                        shift_node = f"{s_id}_{d}-{s}"
                        if flow_dict.get(shift_node, {}).get(s_req, 0) > 0:
                            # Use staff name if available
                            staff_name = staffData[s_id].get("name", s_id)
                            assigned_s.append(staff_name)
                    
                    results.append({
                        "Date": d, "Shift": s, "Room": r,
                        "Faculty_1": assigned_f[0] if len(assigned_f) > 0 else "---",
                        "Faculty_2": assigned_f[1] if len(assigned_f) > 1 else "---",
                        "Staff": assigned_s[0] if len(assigned_s) > 0 else "---"
                    })
    
    # Status
    status = {
        "success": True,
        "total_positions": total_req,
        "filled_positions": int(current_flow),
        "empty_positions": int(total_req - current_flow),
        "message": "✔ Deployment Successful. All positions filled." if current_flow >= total_req 
                   else f"⚠ Warning: Not enough supply. {int(total_req - current_flow)} spots empty."
    }
    
    return results, status

if __name__ == "__main__":
    formal_scheduler()
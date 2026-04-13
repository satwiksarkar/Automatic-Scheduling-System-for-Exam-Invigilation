import schedule
import json

facultyData = {
    "F1": {"name": "Alice", "priority_dates": ["D1"], "emergency_shifts": []},
    "F2": {"name": "Bob", "priority_dates": [], "emergency_shifts": ["D2-Morning"]},
    "F3": {"name": "Charlie", "priority_dates": [], "emergency_shifts": []},
}
staffData = {
    "S1": {"name": "Dave", "priority_dates": [], "emergency_shifts": []},
    "S2": {"name": "Eve", "priority_dates": [], "emergency_shifts": []},
}

results, status = schedule.formal_scheduler_api(
    m_count=3,
    p_count=2,
    n_count=1,
    k_count=2, 
    facultyData=facultyData,
    staffData=staffData
)

print(json.dumps(status, indent=2))
for r in results:
    print(r)

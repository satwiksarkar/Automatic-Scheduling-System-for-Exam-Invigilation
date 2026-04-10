# Automatic-Scheduling-System-for-Exam-Invigilation

A web-based application for managing exam invigilation schedules with automatic optimization using network flow algorithms.

## Features

✨ **Modern Web Interface**
- Intuitive form-based data entry
- Real-time schedule generation
- Responsive design for desktop and mobile

📊 **Advanced Scheduling**
- Optimized faculty and staff deployment
- Preference-based assignment
- Emergency exclusion handling

💾 **Excel Export**
- One-click export to Excel format
- Properly formatted spreadsheet output

## Project Structure

```
project_1_did/
├── app.py                 # Flask backend application
├── schedule.py           # Scheduling algorithm and API
├── requirements.txt      # Python dependencies
├── templates/
│   └── index.html       # Main HTML page
└── static/
    ├── style.css        # CSS styling
    └── script.js        # Frontend JavaScript
```

## Setup Instructions

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Application

```bash
python app.py
```

The application will start at `http://localhost:5000`

### 3. Access the Web Interface

Open your browser and navigate to:
```
http://localhost:5000
```

## How to Use

### Step 1: System Configuration
- Enter the number of faculty members
- Enter the number of staff members
- Enter the number of examination rooms
- Enter the number of examination dates
- Click "Generate Input Forms"

### Step 2: Faculty Preferences
For each faculty member:
- Enter priority dates (e.g., D1,D2,D3)
- Enter emergency exclusions (e.g., D1-Morning,D2-Afternoon)

### Step 3: Staff Preferences
For each staff member:
- Enter priority dates (e.g., D1,D2)
- Enter emergency exclusions (e.g., D1-Afternoon)

### Step 4: Generate Schedule
- Click "Generate Schedule"
- View the optimized invigilation deployment chart
- Review the assignment status

### Step 5: Export Results
- Click "📊 Export to Excel" to download the schedule
- The Excel file will be saved with a timestamp

## Technical Details

### Backend Technology
- **Framework**: Flask (Python)
- **Algorithm**: NetworkX Max Flow Min Cost
- **Data Processing**: Pandas
- **Excel Export**: OpenPyXL

### Frontend Technology
- **HTML5**: Semantic markup
- **CSS3**: Responsive design with gradients and animations
- **JavaScript**: Vanilla JS for form handling and API calls
- **No external dependencies**: Pure vanilla implementation

## Algorithm Overview

The system uses a directed graph-based approach with cost minimization:

1. **Graph Construction**: Creates a network with nodes for personnel, dates, shifts, and rooms
2. **Cost Assignment**: 
   - Extreme penalty (5000) for emergency exclusions
   - Lower penalties for non-priority dates
   - Optimal costs for priority dates
3. **Flow Optimization**: Uses max flow with minimum cost algorithm
4. **Assignment**: Extracts faculty and staff assignments from the flow solution

## Input Format Guide

### Priority Dates Format
- Single date: `D1`
- Multiple dates: `D1,D2,D3`
- Dates are listed in order of preference

### Emergency Exclusions Format
- Single exclusion: `D1-Morning`
- Multiple exclusions: `D1-Morning,D2-Afternoon`
- Format: `Date-Shift` where Shift is "Morning" or "Afternoon"

## Error Handling

The system validates:
- Positive integer inputs for counts
- Valid date format in preferences
- Sufficient capacity for assignments
- Network flow feasibility

## Performance

- Handles up to 50 faculty members
- Handles up to 50 staff members
- Handles up to 50 examination rooms
- Handles up to 30 examination dates
- Schedule generation typically completes in <5 seconds

## Troubleshooting

### Port Already in Use
If port 5000 is already in use, modify the last line of `app.py`:
```python
if __name__ == '__main__':
    app.run(debug=True, port=8000)  # Change port here
```

### Missing Dependencies
Reinstall dependencies:
```bash
pip install -r requirements.txt --upgrade
```

### Excel Export Not Working
Ensure openpyxl is installed:
```bash
pip install openpyxl
```

## License

This project is part of the exam administration system.

## Support

For issues or questions, please refer to the schedule.py documentation or check the browser console for JavaScript errors.

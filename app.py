from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
from io import BytesIO
import math
import networkx as nx
from datetime import datetime
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Create Flask app with correct paths
app = Flask(__name__, template_folder='templates', static_folder='static')

# Import the scheduling logic
from schedule import formal_scheduler_api

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/schedule', methods=['POST'])
def generate_schedule():
    """Generate the invigilation schedule based on input data"""
    try:
        data = request.json
        
        m_count = int(data['faculties_count'])
        p_count = int(data['staff_count'])
        n_count = int(data['rooms_count'])
        k_count = int(data['dates_count'])
        dates_list = data.get('dates', None)
        
        facultyData = data['facultyData']
        staffData = data['staffData']
        
        # Call the scheduling function with actual dates
        results, status = formal_scheduler_api(
            m_count, p_count, n_count, k_count,
            facultyData, staffData, dates_list
        )
        
        return jsonify({
            'success': True,
            'results': results,
            'status': status
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/download-excel', methods=['POST'])
def download_excel():
    """Generate and download Excel file of the schedule with routine display"""
    try:
        data = request.json
        results = data['results']
        
        # Create workbook
        workbook = Workbook()
        workbook.remove(workbook.active)
        
        # --- SHEET 1: Detail Schedule ---
        detail_sheet = workbook.create_sheet('Schedule Details', 0)
        
        # Headers
        headers = ['Date', 'Shift', 'Room', 'Faculty 1', 'Faculty 2', 'Staff']
        detail_sheet.append(headers)
        
        # Add data
        for row in results:
            detail_sheet.append([
                row.get('Date', ''),
                row.get('Shift', ''),
                row.get('Room', ''),
                row.get('Faculty_1', '---'),
                row.get('Faculty_2', '---'),
                row.get('Staff', '---')
            ])
        
        # Format detail sheet
        header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
        header_font = Font(bold=True, color='FFFFFF', size=11)
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        center_alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        
        for cell in detail_sheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center_alignment
            cell.border = border
        
        for row in detail_sheet.iter_rows(min_row=2, max_row=detail_sheet.max_row, min_col=1, max_col=6):
            for cell in row:
                cell.border = border
                cell.alignment = center_alignment
        
        for column in detail_sheet.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 3, 50)
            detail_sheet.column_dimensions[column_letter].width = adjusted_width
        
        # --- SHEET 2: Personnel Routine ---
        routine_sheet = workbook.create_sheet('Personnel Routine', 1)
        
        # Extract all personnel names and their assignments
        personal_assignments = {}
        
        for row in results:
            date = row.get('Date', '')
            shift = row.get('Shift', '')
            room = row.get('Room', '')
            
            # Faculty 1
            fac1 = row.get('Faculty_1', '')
            if fac1 and fac1 != '---':
                if fac1 not in personal_assignments:
                    personal_assignments[fac1] = {'type': 'Faculty', 'assignments': []}
                personal_assignments[fac1]['assignments'].append(f"{date} ({shift}) - Room {room}")
            
            # Faculty 2
            fac2 = row.get('Faculty_2', '')
            if fac2 and fac2 != '---':
                if fac2 not in personal_assignments:
                    personal_assignments[fac2] = {'type': 'Faculty', 'assignments': []}
                personal_assignments[fac2]['assignments'].append(f"{date} ({shift}) - Room {room}")
            
            # Staff
            staff = row.get('Staff', '')
            if staff and staff != '---':
                if staff not in personal_assignments:
                    personal_assignments[staff] = {'type': 'Staff', 'assignments': []}
                personal_assignments[staff]['assignments'].append(f"{date} ({shift}) - Room {room}")
        
        # Create routine display
        routine_sheet.append(['PERSONNEL INVIGILATION ROUTINE', '', '', ''])
        routine_sheet.append(['', '', '', ''])
        
        row_num = 3
        for name in sorted(personal_assignments.keys()):
            info = personal_assignments[name]
            personnel_type = info['type']
            assignments = info['assignments']
            
            # Name and type header
            routine_sheet[f'A{row_num}'] = f"{name} ({personnel_type})"
            routine_sheet[f'A{row_num}'].font = Font(bold=True, size=11, color='FFFFFF')
            routine_sheet[f'A{row_num}'].fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
            routine_sheet.merge_cells(f'A{row_num}:D{row_num}')
            routine_sheet[f'A{row_num}'].alignment = Alignment(horizontal='left', vertical='center')
            
            row_num += 1
            
            # Assignments
            for idx, assignment in enumerate(sorted(assignments), 1):
                routine_sheet[f'A{row_num}'] = idx
                routine_sheet[f'B{row_num}'] = assignment
                routine_sheet[f'A{row_num}'].border = border
                routine_sheet[f'B{row_num}'].border = border
                routine_sheet[f'A{row_num}'].alignment = Alignment(horizontal='center', vertical='center')
                routine_sheet[f'B{row_num}'].alignment = Alignment(horizontal='left', vertical='center')
                row_num += 1
            
            row_num += 1  # Empty row between personnel
        
        # Format routine sheet
        routine_sheet.column_dimensions['A'].width = 5
        routine_sheet.column_dimensions['B'].width = 45
        routine_sheet.column_dimensions['C'].width = 15
        routine_sheet.column_dimensions['D'].width = 15
        
        # --- Save to BytesIO ---
        output = BytesIO()
        workbook.save(output)
        output.seek(0)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"invigilation_schedule_{timestamp}.xlsx"
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

if __name__ == '__main__':
    app.run(debug=True)

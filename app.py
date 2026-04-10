from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
from io import BytesIO
import math
import networkx as nx
from datetime import datetime
import os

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
        
        facultyData = data['facultyData']
        staffData = data['staffData']
        
        # Call the scheduling function
        results, status = formal_scheduler_api(
            m_count, p_count, n_count, k_count,
            facultyData, staffData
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
    """Generate and download Excel file of the schedule"""
    try:
        data = request.json
        results = data['results']
        
        # Create DataFrame
        df = pd.DataFrame(results)
        
        # Create Excel file in memory
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Schedule', index=False)
            
            # Format the Excel sheet
            worksheet = writer.sheets['Schedule']
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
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

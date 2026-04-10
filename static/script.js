let currentScheduleResults = [];

// Generate forms for facultyand staff
function generateForms() {
    const facultyCount = parseInt(document.getElementById('facultyCount').value);
    const staffCount = parseInt(document.getElementById('staffCount').value);
    const datesCount = parseInt(document.getElementById('datesCount').value);

    if (facultyCount <= 0 || staffCount <= 0 || datesCount <= 0) {
        alert('Please enter valid positive numbers');
        return;
    }

    // Generate Faculty Forms
    const facultyContainer = document.getElementById('facultyFormsContainer');
    facultyContainer.innerHTML = '';
    
    for (let i = 1; i <= facultyCount; i++) {
        const formHTML = `
            <div class="personnel-form">
                <h3>Faculty Member F${i}</h3>
                <div class="form-grid">
                    <div class="form-group">
                        <label for="faculty_priority_${i}">Priority Dates (e.g., D1,D2)</label>
                        <input type="text" id="faculty_priority_${i}" placeholder="e.g., D1,D2" value="">
                    </div>
                    <div class="form-group">
                        <label for="faculty_exclusion_${i}">Emergency Exclusions (e.g., D1-Morning,D2-Afternoon)</label>
                        <input type="text" id="faculty_exclusion_${i}" placeholder="e.g., D1-Morning,D2-Afternoon" value="">
                    </div>
                </div>
            </div>
        `;
        facultyContainer.innerHTML += formHTML;
    }

    // Generate Staff Forms
    const staffContainer = document.getElementById('staffFormsContainer');
    staffContainer.innerHTML = '';
    
    for (let i = 1; i <= staffCount; i++) {
        const formHTML = `
            <div class="personnel-form">
                <h3>Staff Member S${i}</h3>
                <div class="form-grid">
                    <div class="form-group">
                        <label for="staff_priority_${i}">Priority Dates (e.g., D1,D2)</label>
                        <input type="text" id="staff_priority_${i}" placeholder="e.g., D1,D2" value="">
                    </div>
                    <div class="form-group">
                        <label for="staff_exclusion_${i}">Emergency Exclusions (e.g., D1-Morning,D2-Afternoon)</label>
                        <input type="text" id="staff_exclusion_${i}" placeholder="e.g., D1-Morning,D2-Afternoon" value="">
                    </div>
                </div>
            </div>
        `;
        staffContainer.innerHTML += formHTML;
    }

    // Show form sections
    document.getElementById('facultySection').style.display = 'block';
    document.getElementById('staffSection').style.display = 'block';
    document.getElementById('submitSection').style.display = 'block';

    // Scroll to faculty section
    document.getElementById('facultySection').scrollIntoView({ behavior: 'smooth' });
}

// Collect form data
function collectFormData() {
    const facultyCount = parseInt(document.getElementById('facultyCount').value);
    const staffCount = parseInt(document.getElementById('staffCount').value);
    const roomsCount = parseInt(document.getElementById('roomsCount').value);
    const datesCount = parseInt(document.getElementById('datesCount').value);

    const facultyData = {};
    for (let i = 1; i <= facultyCount; i++) {
        const priorityInput = document.getElementById(`faculty_priority_${i}`).value;
        const exclusionInput = document.getElementById(`faculty_exclusion_${i}`).value;

        facultyData[`F${i}`] = {
            priority_dates: priorityInput.split(',').map(d => d.trim()).filter(d => d),
            emergency_shifts: exclusionInput.split(',').map(e => e.trim()).filter(e => e)
        };
    }

    const staffData = {};
    for (let i = 1; i <= staffCount; i++) {
        const priorityInput = document.getElementById(`staff_priority_${i}`).value;
        const exclusionInput = document.getElementById(`staff_exclusion_${i}`).value;

        staffData[`S${i}`] = {
            priority_dates: priorityInput.split(',').map(d => d.trim()).filter(d => d),
            emergency_shifts: exclusionInput.split(',').map(e => e.trim()).filter(e => e)
        };
    }

    return {
        faculties_count: facultyCount,
        staff_count: staffCount,
        rooms_count: roomsCount,
        dates_count: datesCount,
        facultyData: facultyData,
        staffData: staffData
    };
}

// Submit and generate schedule
async function submitSchedule() {
    const formData = collectFormData();

    // Show loading spinner
    document.getElementById('loadingSpinner').style.display = 'flex';

    try {
        const response = await fetch('/api/schedule', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(formData)
        });

        const data = await response.json();

        if (data.success) {
            currentScheduleResults = data.results;
            displayResults(data.results, data.status);
        } else {
            showError(data.error);
        }
    } catch (error) {
        showError('Failed to generate schedule: ' + error.message);
    } finally {
        document.getElementById('loadingSpinner').style.display = 'none';
    }
}

// Display results in table
function displayResults(results, status) {
    const resultsBody = document.getElementById('resultsBody');
    resultsBody.innerHTML = '';

    results.forEach(row => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${row.Date}</td>
            <td>${row.Shift}</td>
            <td>${row.Room}</td>
            <td>${row.Faculty_1}</td>
            <td>${row.Faculty_2}</td>
            <td>${row.Staff}</td>
        `;
        resultsBody.appendChild(tr);
    });

    // Display status message
    const statusDiv = document.getElementById('statusMessage');
    statusDiv.innerHTML = status.message;
    statusDiv.className = 'status-message';
    
    if (status.empty_positions > 0) {
        statusDiv.classList.add('warning');
    } else {
        statusDiv.classList.add('warning');
    }

    // Show results section
    document.getElementById('resultsSection').style.display = 'block';
    document.getElementById('resultsSection').scrollIntoView({ behavior: 'smooth' });
}

// Export to Excel
async function exportToExcel() {
    if (currentScheduleResults.length === 0) {
        alert('No results to export');
        return;
    }

    document.getElementById('loadingSpinner').style.display = 'flex';

    try {
        const response = await fetch('/api/download-excel', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                results: currentScheduleResults
            })
        });

        if (response.ok) {
            // Get filename from Content-Disposition header
            const contentDisposition = response.headers.get('content-disposition');
            let filename = 'invigilation_schedule.xlsx';
            if (contentDisposition) {
                const filenameMatch = contentDisposition.match(/filename="?([^"]+)"?/);
                if (filenameMatch) {
                    filename = filenameMatch[1];
                }
            }

            // Download the file
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        } else {
            const errorData = await response.json();
            showError(errorData.error);
        }
    } catch (error) {
        showError('Failed to export Excel: ' + error.message);
    } finally {
        document.getElementById('loadingSpinner').style.display = 'none';
    }
}

// Reset form
function resetForm() {
    document.getElementById('facultyCount').value = '3';
    document.getElementById('staffCount').value = '2';
    document.getElementById('roomsCount').value = '3';
    document.getElementById('datesCount').value = '2';

    document.getElementById('facultySection').style.display = 'none';
    document.getElementById('staffSection').style.display = 'none';
    document.getElementById('submitSection').style.display = 'none';
    document.getElementById('resultsSection').style.display = 'none';

    currentScheduleResults = [];

    document.getElementById('configSection').scrollIntoView({ behavior: 'smooth' });
}

// Show error message
function showError(message) {
    const statusDiv = document.getElementById('statusMessage');
    statusDiv.innerHTML = '❌ Error: ' + message;
    statusDiv.className = 'status-message error';
    document.getElementById('resultsSection').style.display = 'block';
    document.getElementById('resultsSection').scrollIntoView({ behavior: 'smooth' });
}

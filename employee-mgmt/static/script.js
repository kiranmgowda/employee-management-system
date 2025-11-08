let currentPage = 1;
let perPage = 10;
let isEditing = false;

// Check authentication on page load
document.addEventListener("DOMContentLoaded", () => {
    checkAuthentication();
    setupEventListeners();
    fetchEmployees();
});

function checkAuthentication() {
    const token = localStorage.getItem('token');
    const username = localStorage.getItem('username');
    if (!token) {
        window.location.href = '/login';
        return;
    }
    
    // Display welcome message
    document.getElementById('welcome-msg').textContent = `Welcome KIRAN`;
}

function setupEventListeners() {
    // Search functionality
    document.getElementById("search-box").addEventListener('input', () => {
        currentPage = 1;
        fetchEmployees();
    });
    
    // Form submission
    document.getElementById("emp-form").addEventListener('submit', submitForm);
    
    // Add new employee button
    document.getElementById("add-new-btn").addEventListener('click', showAddForm);
    
    // Cancel button
    document.getElementById("cancel-btn").addEventListener('click', hideForm);
    
    // Logout button
    document.getElementById("logout-btn").addEventListener('click', logout);
}

async function fetchEmployees(page = 1) {
    const token = localStorage.getItem('token');
    const search = document.getElementById("search-box").value.trim();
    
    try {
        const response = await fetch(`/api/employees?page=${page}&per_page=${perPage}&search=${encodeURIComponent(search)}`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });
        
        if (response.status === 401) {
            localStorage.clear();
            window.location.href = '/login';
            return;
        }
        
        const data = await response.json();
        
        if (response.ok) {
            renderEmployeeTable(data.employees);
            renderPagination(data.page, Math.ceil(data.total / data.per_page), data.total);
        } else {
            showError(data.error);
        }
    } catch (error) {
        showError('Failed to fetch employees');
    }
}

function renderEmployeeTable(employees) {
    const tbody = document.querySelector("#emp-table tbody");
    tbody.innerHTML = "";
    
    if (employees.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" style="text-align: center; padding: 20px;">No employees found</td></tr>';
        return;
    }
    
    employees.forEach(emp => {
        const row = document.createElement("tr");
        row.innerHTML = `
            <td>${emp.name}</td>
            <td>${emp.email}</td>
            <td>${emp.position}</td>
            <td>${emp.department || '-'}</td>
            <td>${emp.salary ? '₹' + parseFloat(emp.salary).toLocaleString("en-IN") : '-'}</td>
            <td>
                <button class="action-btn btn-edit" onclick="editEmployee('${emp._id}')">Edit</button>
                <button class="action-btn btn-delete" onclick="deleteEmployee('${emp._id}')">Delete</button>
            </td>
        `;
        tbody.appendChild(row);
    });
}

function renderPagination(current, totalPages, totalItems) {
    const container = document.getElementById("pagination");
    container.innerHTML = '';
    
    if (totalPages <= 1) return;
    
    // Previous button
    if (current > 1) {
        const prevBtn = document.createElement('button');
        prevBtn.textContent = 'Previous';
        prevBtn.onclick = () => {
            currentPage = current - 1;
            fetchEmployees(currentPage);
        };
        container.appendChild(prevBtn);
    }
    
    // Page numbers
    const startPage = Math.max(1, current - 2);
    const endPage = Math.min(totalPages, current + 2);
    
    for (let i = startPage; i <= endPage; i++) {
        const btn = document.createElement('button');
        btn.textContent = i;
        btn.disabled = (i === current);
        btn.onclick = () => {
            currentPage = i;
            fetchEmployees(currentPage);
        };
        container.appendChild(btn);
    }
    
    // Next button
    if (current < totalPages) {
        const nextBtn = document.createElement('button');
        nextBtn.textContent = 'Next';
        nextBtn.onclick = () => {
            currentPage = current + 1;
            fetchEmployees(currentPage);
        };
        container.appendChild(nextBtn);
    }
    
    // Show total count
    const info = document.createElement('span');
    info.style.marginLeft = '20px';
    info.style.color = '#666';
    info.textContent = `Total: ${totalItems} employees`;
    container.appendChild(info);
}

function showAddForm() {
    document.getElementById('form-title').textContent = 'Add New Employee';
    document.getElementById('submit-btn').textContent = 'Add Employee';
    document.getElementById('employee-form').style.display = 'block';
    document.getElementById('emp-form').reset();
    document.getElementById('emp-id').value = '';
    isEditing = false;
}

function hideForm() {
    document.getElementById('employee-form').style.display = 'none';
    document.getElementById('emp-form').reset();
    isEditing = false;
}

async function editEmployee(id) {
    const token = localStorage.getItem('token');
    
    try {
        const response = await fetch(`/api/employees?search=`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });
        
        const data = await response.json();
        const employee = data.employees.find(emp => emp._id === id);
        
        if (employee) {
            document.getElementById('name').value = employee.name || '';
            document.getElementById('email').value = employee.email || '';
            document.getElementById('position').value = employee.position || '';
            document.getElementById('department').value = employee.department || '';
            document.getElementById('salary').value = employee.salary || '';
            document.getElementById('joiningDate').value = employee.joiningDate ? employee.joiningDate.split('T')[0] : '';
            document.getElementById('emp-id').value = employee._id;
            
            document.getElementById('form-title').textContent = 'Edit Employee';
            document.getElementById('submit-btn').textContent = 'Update Employee';
            document.getElementById('employee-form').style.display = 'block';
            isEditing = true;
        }
    } catch (error) {
        showError('Failed to load employee data');
    }
}

async function deleteEmployee(id) {
    if (!confirm('Are you sure you want to delete this employee?')) {
        return;
    }
    
    const token = localStorage.getItem('token');
    
    try {
        const response = await fetch(`/api/employees/${id}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showSuccess(data.message);
            fetchEmployees(currentPage);
        } else {
            showError(data.error);
        }
    } catch (error) {
        showError('Failed to delete employee');
    }
}

async function submitForm(e) {
    e.preventDefault();
    
    const token = localStorage.getItem('token');
    const id = document.getElementById("emp-id").value;
    
    const employeeData = {
        name: document.getElementById("name").value,
        email: document.getElementById("email").value,
        position: document.getElementById("position").value,
        department: document.getElementById("department").value,
        salary: document.getElementById("salary").value,
        joiningDate: document.getElementById("joiningDate").value
    };
    
    const url = id ? `/api/employees/${id}` : '/api/employees';
    const method = id ? 'PUT' : 'POST';
    
    try {
        const response = await fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(employeeData)
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showSuccess(data.message);
            hideForm();
            fetchEmployees(currentPage);
        } else {
            showError(Array.isArray(data.error) ? data.error.join(', ') : data.error);
        }
    } catch (error) {
        showError('Failed to save employee');
    }
}

async function logout() {
    const token = localStorage.getItem('token');
    
    try {
        await fetch('/api/logout', {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });
    } catch (error) {
        // Continue with logout even if API call fails
    }
    
    localStorage.clear();
    window.location.href = '/login';
}

function showError(message) {
    alert('Error: ' + message);
}

function showSuccess(message) {
    alert('Success: ' + message);
}

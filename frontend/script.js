// API Configuration
const API_BASE_URL = 'http://localhost:8000/api/tasks';

// State management
let tasks = [];
let taskIdCounter = 1;

// DOM Elements
const taskForm = document.getElementById('taskForm');
const bulkInput = document.getElementById('bulkInput');
const loadBulkBtn = document.getElementById('loadBulkBtn');
const analyzeBtn = document.getElementById('analyzeBtn');
const suggestBtn = document.getElementById('suggestBtn');
const matrixBtn = document.getElementById('matrixBtn');
const clearTasksBtn = document.getElementById('clearTasksBtn');
const tasksList = document.getElementById('tasksList');
const taskCount = document.getElementById('taskCount');
const outputSection = document.getElementById('outputSection');
const loadingIndicator = document.getElementById('loadingIndicator');
const errorMessage = document.getElementById('errorMessage');
const resultsContainer = document.getElementById('resultsContainer');
const matrixContainer = document.getElementById('matrixContainer');
const strategySelect = document.getElementById('strategy');
const importanceSlider = document.getElementById('importance');
const importanceValue = document.getElementById('importanceValue');
const listViewBtn = document.getElementById('listViewBtn');
const matrixViewBtn = document.getElementById('matrixViewBtn');
const outputTitle = document.getElementById('outputTitle');

// Current view state
let currentView = 'list'; // 'list' or 'matrix'
let currentMatrixData = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    updateTasksList();
});

// Event Listeners
function setupEventListeners() {
    taskForm.addEventListener('submit', handleAddTask);
    loadBulkBtn.addEventListener('click', handleLoadBulk);
    analyzeBtn.addEventListener('click', handleAnalyze);
    suggestBtn.addEventListener('click', handleSuggest);
    matrixBtn.addEventListener('click', handleMatrix);
    clearTasksBtn.addEventListener('click', handleClearTasks);
    listViewBtn.addEventListener('click', () => switchView('list'));
    matrixViewBtn.addEventListener('click', () => switchView('matrix'));
    importanceSlider.addEventListener('input', (e) => {
        importanceValue.textContent = e.target.value;
    });
}

// Handle Add Single Task
function handleAddTask(e) {
    e.preventDefault();
    
    const title = document.getElementById('title').value.trim();
    const dueDate = document.getElementById('dueDate').value || null;
    const estimatedHours = document.getElementById('estimatedHours').value || null;
    const importance = parseInt(document.getElementById('importance').value);
    const dependenciesInput = document.getElementById('dependencies').value.trim();
    
    // Parse dependencies
    const dependencies = dependenciesInput
        ? dependenciesInput.split(',').map(id => parseInt(id.trim())).filter(id => !isNaN(id))
        : [];
    
    // Create task object
    const task = {
        id: taskIdCounter++,
        title,
        due_date: dueDate,
        estimated_hours: estimatedHours ? parseInt(estimatedHours) : null,
        importance,
        dependencies
    };
    
    // Validate
    if (!task.title) {
        showError('Task title is required');
        return;
    }
    
    if (task.importance < 1 || task.importance > 10) {
        showError('Importance must be between 1 and 10');
        return;
    }
    
    // Add to tasks array
    tasks.push(task);
    updateTasksList();
    
    // Reset form
    taskForm.reset();
    importanceValue.textContent = '5';
    
    showSuccess('Task added successfully!');
}

// Handle Load Bulk JSON
function handleLoadBulk() {
    const jsonInput = bulkInput.value.trim();
    
    if (!jsonInput) {
        showError('Please paste JSON data');
        return;
    }
    
    try {
        const parsedTasks = JSON.parse(jsonInput);
        
        if (!Array.isArray(parsedTasks)) {
            showError('JSON must be an array of tasks');
            return;
        }
        
        // Validate and add IDs
        parsedTasks.forEach((task, index) => {
            if (!task.id) {
                task.id = taskIdCounter++;
            }
            if (!task.title) {
                throw new Error(`Task at index ${index} is missing a title`);
            }
            if (!task.importance || task.importance < 1 || task.importance > 10) {
                throw new Error(`Task "${task.title}" has invalid importance`);
            }
        });
        
        // Add to tasks
        tasks = [...tasks, ...parsedTasks];
        updateTasksList();
        bulkInput.value = '';
        
        showSuccess(`Added ${parsedTasks.length} tasks successfully!`);
    } catch (error) {
        showError(`Invalid JSON: ${error.message}`);
    }
}

// Update Tasks List Display
function updateTasksList() {
    taskCount.textContent = tasks.length;
    
    if (tasks.length === 0) {
        tasksList.innerHTML = '<p class="empty-message">No tasks added yet</p>';
        clearTasksBtn.classList.add('hidden');
        analyzeBtn.disabled = true;
        suggestBtn.disabled = true;
        return;
    }
    
    clearTasksBtn.classList.remove('hidden');
    analyzeBtn.disabled = false;
    suggestBtn.disabled = false;
    
    tasksList.innerHTML = tasks.map(task => `
        <div class="task-item">
            <div class="task-item-content">
                <div class="task-item-title">${escapeHtml(task.title)}</div>
                <div class="task-item-details">
                    ID: ${task.id} | 
                    Importance: ${task.importance}/10 | 
                    ${task.due_date ? `Due: ${task.due_date}` : 'No due date'} | 
                    ${task.estimated_hours ? `${task.estimated_hours}h` : 'No estimate'}
                    ${task.dependencies && task.dependencies.length > 0 ? ` | Depends on: ${task.dependencies.join(', ')}` : ''}
                </div>
            </div>
            <button class="task-item-remove" onclick="removeTask(${task.id})">Remove</button>
        </div>
    `).join('');
}

// Remove Task
function removeTask(taskId) {
    tasks = tasks.filter(task => task.id !== taskId);
    updateTasksList();
}

// Handle Matrix View
async function handleMatrix() {
    showLoading();
    hideError();
    
    try {
        const response = await fetch(`${API_BASE_URL}/matrix/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(tasks)
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Failed to generate matrix');
        }
        
        const matrixData = await response.json();
        currentMatrixData = matrixData;
        switchView('matrix');
        displayMatrix(matrixData);
        
    } catch (error) {
        showError(`Error: ${error.message}`);
    } finally {
        hideLoading();
    }
}

// Handle Clear All Tasks
function handleClearTasks() {
    if (confirm('Are you sure you want to clear all tasks?')) {
        tasks = [];
        taskIdCounter = 1;
        updateTasksList();
        hideResults();
    }
}

// Handle Analyze
async function handleAnalyze() {
    const strategy = strategySelect.value;
    
    showLoading();
    hideError();
    
    try {
        const response = await fetch(`${API_BASE_URL}/analyze/?strategy=${strategy}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(tasks)
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Failed to analyze tasks');
        }
        
        const scoredTasks = await response.json();
        displayResults(scoredTasks, strategy);
        
    } catch (error) {
        showError(`Error: ${error.message}`);
    } finally {
        hideLoading();
    }
}

// Handle Suggest
async function handleSuggest() {
    showLoading();
    hideError();
    
    try {
        const response = await fetch(`${API_BASE_URL}/suggest/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(tasks)
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Failed to get suggestions');
        }
        
        const data = await response.json();
        displaySuggestions(data.suggestions, data.message);
        
    } catch (error) {
        showError(`Error: ${error.message}`);
    } finally {
        hideLoading();
    }
}

// Display Analysis Results
function displayResults(scoredTasks, strategy) {
    const strategyNames = {
        'smart_balance': 'Smart Balance',
        'fastest_wins': 'Fastest Wins',
        'high_impact': 'High Impact',
        'deadline_driven': 'Deadline Driven'
    };
    
    const html = `
        <div class="results-header">
            <h3>Sorted by Priority Score</h3>
            <span class="strategy-badge">${strategyNames[strategy]}</span>
            <button id="viewLearnedWeightsBtn" class="btn btn-small btn-info">📊 View Learned Weights</button>
        </div>
        
        <table class="results-table">
            <thead>
                <tr>
                    <th>Rank</th>
                    <th>Task</th>
                    <th>Score</th>
                    <th>Priority</th>
                    <th>Due Date</th>
                    <th>Effort</th>
                    <th>Importance</th>
                    <th>Explanation</th>
                    <th>Helpful?</th>
                </tr>
            </thead>
            <tbody>
                ${scoredTasks.map((task, index) => `
                    <tr>
                        <td><strong>${index + 1}</strong></td>
                        <td>
                            <strong>${escapeHtml(task.title)}</strong>
                            ${task.in_cycle ? '<br><span class="cycle-warning">⚠️ Circular Dependency</span>' : ''}
                        </td>
                        <td><span class="score-display">${task.score}</span></td>
                        <td><span class="priority-badge priority-${task.priority_level}">${task.priority_level}</span></td>
                        <td>${task.due_date || 'N/A'}</td>
                        <td>${task.estimated_hours ? task.estimated_hours + 'h' : 'N/A'}</td>
                        <td>${task.importance}/10</td>
                        <td><span class="explanation-text">${escapeHtml(task.explanation)}</span></td>
                        <td>
                            <div class="feedback-buttons">
                                <button class="feedback-btn thumbs-up" onclick="submitFeedback(${task.id}, true, '${strategy}')" title="Helpful">👍</button>
                                <button class="feedback-btn thumbs-down" onclick="submitFeedback(${task.id}, false, '${strategy}')" title="Not helpful">👎</button>
                            </div>
                        </td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
    `;
    
    resultsContainer.innerHTML = html;
    showResults();
    
    // Attach event listener to view learned weights button
    setTimeout(() => {
        const viewBtn = document.getElementById('viewLearnedWeightsBtn');
        if (viewBtn) {
            viewBtn.addEventListener('click', () => viewLearnedWeights(strategy));
        }
    }, 0);
}

// Display Matrix
function displayMatrix(matrixData) {
    const { matrix, summary } = matrixData;
    
    const html = `
        <div class="matrix-summary">
            <div class="summary-item">
                <strong>${summary.do_first_count}</strong>
                <span>Do First (Urgent + Important)</span>
            </div>
            <div class="summary-item">
                <strong>${summary.schedule_count}</strong>
                <span>Schedule (Important)</span>
            </div>
            <div class="summary-item">
                <strong>${summary.delegate_count}</strong>
                <span>Delegate (Urgent)</span>
            </div>
            <div class="summary-item">
                <strong>${summary.eliminate_count}</strong>
                <span>Eliminate/Defer</span>
            </div>
        </div>
        
        <div class="matrix-grid">
            ${renderQuadrant(matrix.do_first, 'Do First', 'q1', '🔴 Urgent + Important', summary.do_first_count)}
            ${renderQuadrant(matrix.schedule, 'Schedule', 'q2', '🟢 Important, Not Urgent', summary.schedule_count)}
            ${renderQuadrant(matrix.delegate, 'Delegate', 'q3', '🟡 Urgent, Not Important', summary.delegate_count)}
            ${renderQuadrant(matrix.eliminate, 'Eliminate', 'q4', '⚪ Not Urgent, Not Important', summary.eliminate_count)}
        </div>
    `;
    
    matrixContainer.innerHTML = html;
    showResults();
}

function renderQuadrant(tasks, title, className, subtitle, count) {
    if (tasks.length === 0) {
        return `
            <div class="matrix-quadrant ${className}">
                <h3>${title}</h3>
                <div class="quadrant-subtitle">${subtitle}</div>
                <span class="quadrant-count">${count}</span>
                <div class="matrix-empty">No tasks in this quadrant</div>
            </div>
        `;
    }
    
    return `
        <div class="matrix-quadrant ${className}">
            <h3>${title}</h3>
            <div class="quadrant-subtitle">${subtitle}</div>
            <span class="quadrant-count">${count}</span>
            ${tasks.map(task => `
                <div class="matrix-task">
                    <div class="matrix-task-title">${escapeHtml(task.title)}</div>
                    <div class="matrix-task-meta">
                        <span>⭐ ${task.importance}/10</span>
                        ${task.due_date ? `<span>📅 ${task.due_date}</span>` : ''}
                        ${task.estimated_hours ? `<span>⏱️ ${task.estimated_hours}h</span>` : ''}
                        <span>Score: ${task.score}</span>
                    </div>
                </div>
            `).join('')}
        </div>
    `;
}

// Switch between list and matrix views
function switchView(view) {
    currentView = view;
    
    if (view === 'list') {
        listViewBtn.classList.add('active');
        matrixViewBtn.classList.remove('active');
        resultsContainer.classList.remove('hidden');
        matrixContainer.classList.add('hidden');
        outputTitle.textContent = '📊 Analysis Results';
    } else {
        listViewBtn.classList.remove('active');
        matrixViewBtn.classList.add('active');
        resultsContainer.classList.add('hidden');
        matrixContainer.classList.remove('hidden');
        outputTitle.textContent = '🎯 Eisenhower Matrix';
        
        // If we don't have matrix data yet, fetch it
        if (!currentMatrixData && tasks.length > 0) {
            handleMatrix();
        }
    }
}

// Show/Hide Results
function showResults() {
    outputSection.classList.remove('hidden');
    outputSection.scrollIntoView({ behavior: 'smooth' });
}

function hideResults() {
    outputSection.classList.add('hidden');
    resultsContainer.innerHTML = '';
    matrixContainer.innerHTML = '';
    currentMatrixData = null;
}

// Display Suggestions
function displaySuggestions(suggestions, message) {
    const html = `
        <div class="results-header">
            <h3>${escapeHtml(message)}</h3>
            <span class="strategy-badge">Smart Balance</span>
        </div>
        
        <div class="suggestions-container">
            ${suggestions.map((task, index) => `
                <div class="suggestion-card">
                    <div class="suggestion-rank">#${index + 1}</div>
                    <div class="suggestion-title">${escapeHtml(task.title)}</div>
                    <div class="suggestion-score">Score: ${task.score}</div>
                    <div class="suggestion-details">
                        <div class="detail-item">
                            <div class="detail-label">Priority Level</div>
                            <div class="detail-value">
                                <span class="priority-badge priority-${task.priority_level}">${task.priority_level}</span>
                            </div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Due Date</div>
                            <div class="detail-value">${task.due_date || 'Not set'}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Estimated Effort</div>
                            <div class="detail-value">${task.estimated_hours ? task.estimated_hours + ' hours' : 'Not set'}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Importance</div>
                            <div class="detail-value">${task.importance}/10</div>
                        </div>
                    </div>
                    <div class="explanation-text">
                        <strong>Why this task?</strong> ${escapeHtml(task.explanation)}
                    </div>
                    ${task.in_cycle ? '<div class="cycle-warning">⚠️ This task is part of a circular dependency</div>' : ''}
                </div>
            `).join('')}
        </div>
    `;
    
    resultsContainer.innerHTML = html;
    showResults();
}

// UI Helper Functions
function showLoading() {
    loadingIndicator.classList.remove('hidden');
    resultsContainer.innerHTML = '';
    matrixContainer.innerHTML = '';
}

function hideLoading() {
    loadingIndicator.classList.add('hidden');
}

function showError(message) {
    errorMessage.textContent = message;
    errorMessage.classList.remove('hidden');
    outputSection.classList.remove('hidden');
    setTimeout(() => {
        errorMessage.classList.add('hidden');
    }, 5000);
}

function hideError() {
    errorMessage.classList.add('hidden');
}

function showSuccess(message) {
    // Create temporary success message
    const successDiv = document.createElement('div');
    successDiv.style.cssText = 'position: fixed; top: 20px; right: 20px; background: #48bb78; color: white; padding: 15px 25px; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.15); z-index: 1000; animation: slideIn 0.3s ease-out;';
    successDiv.textContent = message;
    document.body.appendChild(successDiv);
    
    setTimeout(() => {
        successDiv.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => successDiv.remove(), 300);
    }, 3000);
}

// Utility function to escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Submit feedback for learning system
async function submitFeedback(taskId, wasHelpful, strategy) {
    try {
        const response = await fetch(`${API_BASE_URL}/feedback/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                task_id: taskId,
                was_helpful: wasHelpful,
                strategy_used: strategy
            })
        });
        
        if (!response.ok) {
            throw new Error('Failed to submit feedback');
        }
        
        const result = await response.json();
        
        // Show success message
        const message = wasHelpful ? 
            '✅ Thanks! Your feedback helps improve recommendations.' :
            '📝 Thanks for your feedback. We\'ll adjust future suggestions.';
        
        showSuccess(message);
        
        // If learned weights are available, show notification
        if (result.learned_weights) {
            setTimeout(() => {
                showSuccess(`🧠 Algorithm updated! ${result.feedback_count} feedbacks processed.`);
            }, 1500);
        }
        
    } catch (error) {
        showError(`Failed to submit feedback: ${error.message}`);
    }
}

// View learned weights
async function viewLearnedWeights(strategy) {
    try {
        const response = await fetch(`${API_BASE_URL}/learned-weights/?strategy=${strategy}`);
        
        if (!response.ok) {
            throw new Error('Failed to fetch learned weights');
        }
        
        const data = await response.json();
        
        if (data.weights) {
            const weightsHtml = `
                <div class="learned-weights-modal">
                    <div class="modal-content">
                        <h3>🧠 Learned Weights for ${strategy}</h3>
                        <p>Based on ${data.feedback_count} user feedbacks</p>
                        <div class="weights-display">
                            <div class="weight-item">
                                <span class="weight-label">Importance (I)</span>
                                <div class="weight-bar">
                                    <div class="weight-fill" style="width: ${data.weights.I * 100}%"></div>
                                </div>
                                <span class="weight-value">${(data.weights.I * 100).toFixed(1)}%</span>
                            </div>
                            <div class="weight-item">
                                <span class="weight-label">Urgency (U)</span>
                                <div class="weight-bar">
                                    <div class="weight-fill" style="width: ${data.weights.U * 100}%"></div>
                                </div>
                                <span class="weight-value">${(data.weights.U * 100).toFixed(1)}%</span>
                            </div>
                            <div class="weight-item">
                                <span class="weight-label">Effort (E)</span>
                                <div class="weight-bar">
                                    <div class="weight-fill" style="width: ${data.weights.E * 100}%"></div>
                                </div>
                                <span class="weight-value">${(data.weights.E * 100).toFixed(1)}%</span>
                            </div>
                            <div class="weight-item">
                                <span class="weight-label">Dependencies (D)</span>
                                <div class="weight-bar">
                                    <div class="weight-fill" style="width: ${data.weights.D * 100}%"></div>
                                </div>
                                <span class="weight-value">${(data.weights.D * 100).toFixed(1)}%</span>
                            </div>
                        </div>
                        <button onclick="closeWeightsModal()" class="btn btn-secondary">Close</button>
                    </div>
                </div>
            `;
            
            const modal = document.createElement('div');
            modal.id = 'weightsModal';
            modal.innerHTML = weightsHtml;
            document.body.appendChild(modal);
        } else {
            showSuccess(`ℹ️ ${data.message || 'No learned weights available yet. Keep providing feedback!'}`);
        }
        
    } catch (error) {
        showError(`Failed to fetch learned weights: ${error.message}`);
    }
}

function closeWeightsModal() {
    const modal = document.getElementById('weightsModal');
    if (modal) {
        modal.remove();
    }
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);

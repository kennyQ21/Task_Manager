# 🎯 Smart Task Analyzer

A sophisticated task management system that intelligently scores and prioritizes tasks based on multiple weighted factors including urgency, importance, effort, and dependencies.

## 📋 Table of Contents

- [Features](#features)
- [Setup Instructions](#setup-instructions)
- [Algorithm Explanation](#algorithm-explanation)
- [Design Decisions](#design-decisions)
- [Usage Guide](#usage-guide)
- [API Documentation](#api-documentation)
- [Testing](#testing)
- [Bonus Challenges](#bonus-challenges)
- [Time Breakdown](#time-breakdown)
- [Future Improvements](#future-improvements)

## ✨ Features

- **Intelligent Priority Scoring**: Multi-factor algorithm that balances urgency, importance, effort, and dependencies
- **Multiple Sorting Strategies**: 
  - Smart Balance (recommended)
  - Fastest Wins (prioritize low-effort tasks)
  - High Impact (prioritize importance)
  - Deadline Driven (prioritize due dates)
- **Circular Dependency Detection**: Automatically detects and flags tasks in circular dependency chains
- **Visual Priority Indicators**: Color-coded HIGH/MEDIUM/LOW priority levels
- **Task Suggestions**: Get top 3 recommended tasks to work on
- **Flexible Input**: Add tasks individually or bulk import via JSON
- **Responsive Design**: Works seamlessly on desktop and mobile devices
- **🎁 BONUS: Date Intelligence**: Business day calculations (skips weekends & holidays)
- **🎁 BONUS: Eisenhower Matrix**: 2D visualization of tasks by urgency and importance
- **🎁 BONUS: Learning System**: Machine learning that adapts to user feedback

## 🚀 Setup Instructions

### Prerequisites

- Python 3.8 or higher
- pip (Python package installer)
- A modern web browser (Chrome, Firefox, Safari, Edge)

### Installation Steps

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd Task_Manager
   ```

2. **Create and activate a virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

4. **Run database migrations**
   ```bash
   python manage.py migrate
   ```

5. **Start the Django development server**
   ```bash
   python manage.py runserver
   ```
   The API will be available at `http://localhost:8000`

6. **Open the frontend**
   - Open `frontend/index.html` in your web browser
   - Or use a simple HTTP server:
     ```bash
     cd ../frontend
     python -m http.server 8080
     ```
     Then navigate to `http://localhost:8080`

### Running Tests

```bash
cd backend
python manage.py test tasks
```

All 26 tests should pass successfully (19 core + 7 bonus feature tests).

## 🧮 Algorithm Explanation

### Core Philosophy

The Smart Task Analyzer uses a **weighted sum approach** that normalizes four key factors to a 0-1 scale, then applies configurable strategy weights to produce a final priority score (0-100).

### The Four Factors

#### 1. Importance Score (I)
- **Calculation**: `I = user_importance / 10.0`
- **Range**: 0.1 to 1.0
- **Rationale**: Direct user input on task importance. Linear scaling ensures that importance ratings directly translate to score contribution.

#### 2. Effort Score (E)
- **Calculation**: Inverse relationship with estimated hours
  - ≤2 hours: 1.0 (Quick Win Boost)
  - 3-6 hours: 0.6 (Medium effort)
  - >6 hours: 0.3 (High effort)
  - Missing/Invalid: 0.5 (Neutral)
- **Range**: 0.3 to 1.0
- **Rationale**: "Quick wins" are valuable for momentum. Tasks requiring ≤2 hours get maximum effort score, encouraging completion of smaller tasks that can be finished quickly. This fights procrastination on large projects by surfacing achievable wins.

#### 3. Urgency Score (U)
- **Calculation**: Piecewise linear function based on **business days** until due date (🎁 BONUS: Date Intelligence)
  - Overdue (past): **1.2** (Penalty boost)
  - Due today: 1.0
  - 1-10 business days: Linear decay from 1.0 to 0.0
  - >10 business days: 0.0
  - No due date: 0.1
- **Range**: 0.1 to 1.2
- **Business Day Logic**: Automatically excludes weekends (Saturday/Sunday) and US Federal holidays (New Year's, MLK Day, Presidents Day, Memorial Day, Independence Day, Labor Day, Thanksgiving, Christmas)
- **Rationale**: Past-due tasks receive scores >1.0 to strongly prioritize catching up on overdue work. Using business days instead of calendar days provides more realistic urgency - a task due "3 days away" on Friday is actually due Monday (1 business day). The 10-business-day window (~2 weeks) captures typical sprint/iteration lengths.

#### 4. Dependency Score (D)
- **Calculation**: `D = min(1.0, transitive_blocked_count / 5.0)`
- **Range**: 0.0 to 1.0
- **Rationale**: Tasks that block other tasks (directly or transitively) should be prioritized to unblock team members. Uses transitive dependency counting via reverse graph traversal to identify tasks with cascading impact. Capped at 5 blocked tasks for normalization.

### Strategy Weights

Different strategies apply different weight distributions:

| Strategy | Importance | Urgency | Effort | Dependencies |
|----------|-----------|---------|--------|--------------|
| **Smart Balance** | 40% | 30% | 20% | 10% |
| **Fastest Wins** | 10% | 10% | 70% | 10% |
| **High Impact** | 70% | 10% | 0% | 20% |
| **Deadline Driven** | 10% | 80% | 0% | 10% |

### Final Score Calculation

```
priority = (wI × I) + (wU × U) + (wE × E) + (wD × D)

if task_in_cycle:
    priority *= 0.5  # 50% penalty

final_score = priority × 100  # Scale to 0-100
```

### Circular Dependency Handling

**Detection**: Depth-First Search (DFS) with recursion stack tracking identifies cycles in the dependency graph.

**Penalty**: Tasks in cycles receive a 50% score reduction. This discourages circular dependencies while not completely eliminating these tasks from consideration (they may still need attention).

### Edge Case Handling

1. **Missing Data**: 
   - No due date → Urgency = 0.1 (lowest)
   - No effort estimate → Effort = 0.5 (neutral)
   - Invalid importance → Validation error (must be 1-10)

2. **Past-Due Tasks**: 
   - Urgency score > 1.0 ensures they surface to the top
   - Combined with high importance, these can achieve very high scores

3. **Orphaned Dependencies**: 
   - Dependencies referencing non-existent tasks are ignored in calculations
   - No crash or error, just treated as non-blocking

4. **Self-Dependencies**: 
   - Detected as cycles and penalized

## 🎨 Design Decisions

### 1. Backend-Owned Weight Management

**Decision**: Strategy weights are defined in the backend (`scoring.py`) rather than allowing frontend customization.

**Rationale**: 
- Ensures algorithm consistency and prevents gaming the system
- Simplifies frontend code and reduces client-side complexity
- Makes weights auditable and version-controlled
- Future enhancement could add user-configurable weights with validation

### 2. Circular Dependency Approach

**Decision**: Detect cycles and apply 50% score penalty, but don't block them entirely.

**Rationale**:
- Cycles indicate a planning problem that needs human attention
- Complete blocking could hide tasks that still need work
- 50% penalty ensures they're visible but deprioritized
- Visual warnings in UI help users identify and fix circular dependencies

**Alternative Considered**: Treating cycles as errors and refusing to score. Rejected because it's too rigid for real-world messy task lists.

### 3. Overdue Task Handling

**Decision**: Overdue tasks get urgency scores >1.0 (specifically 1.2).

**Rationale**:
- Breaking the 0-1 normalization for overdue tasks creates a "panic mode"
- Ensures past-due work surfaces even when using non-deadline-driven strategies
- 1.2 multiplier provides strong but not overwhelming boost
- Prevents overdue tasks from being buried by high-importance future tasks

**Alternative Considered**: Exponential penalty as tasks get more overdue. Rejected for implementation simplicity and because the exact overdue date is less important than the binary "it's late" signal.

### 4. Transitive Dependency Counting

**Decision**: Use reverse graph traversal to count all transitively blocked tasks, not just direct dependencies.

**Rationale**:
- Task A blocking Task B, which blocks Task C, makes Task A critical
- Direct dependencies only would miss cascading impact
- More accurately reflects real project bottlenecks
- Computational cost is acceptable for typical task list sizes (<1000 tasks)

### 5. Quick Win Threshold

**Decision**: Tasks ≤2 hours get maximum effort score (1.0).

**Rationale**:
- Psychological benefit of completing tasks ("inbox zero" effect)
- 2 hours fits within typical focused work sessions
- Reduces context switching vs starting larger projects
- Based on Pomodoro technique and time management research

### 6. No Persistent Storage Requirement

**Decision**: `/analyze/` endpoint doesn't require database storage; works with ephemeral JSON input.

**Rationale**:
- Faster implementation for assignment timeframe
- Allows instant testing without database setup
- Use case focuses on analysis, not task management
- `/suggest/` endpoint demonstrates model usage for future DB integration

## 📖 Usage Guide

### Adding Tasks Manually

1. Fill out the task form:
   - **Title**: Required, descriptive task name
   - **Due Date**: Optional, leave blank for no deadline
   - **Estimated Hours**: Optional, use for effort tracking
   - **Importance**: Required, 1-10 slider (1=low, 10=critical)
   - **Dependencies**: Optional, comma-separated task IDs

2. Click "Add Task"

### Bulk Import via JSON

Paste a JSON array of tasks:

```json
[
  {
    "title": "Fix login bug",
    "due_date": "2025-11-30",
    "estimated_hours": 3,
    "importance": 8,
    "dependencies": []
  },
  {
    "title": "Write unit tests",
    "due_date": "2025-12-01",
    "estimated_hours": 5,
    "importance": 7,
    "dependencies": [1]
  }
]
```

Click "Load from JSON"

### Analyzing Tasks

1. Select a sorting strategy from the dropdown
2. Click "🚀 Analyze Tasks"
3. View results table with:
   - Rank (1st to last)
   - Priority score (0-100)
   - Priority level (HIGH/MEDIUM/LOW)
   - Explanation of score factors
   - All task details

### Getting Suggestions

Click "💡 Get Top 3 Suggestions" to see the highest-priority tasks formatted as actionable recommendations.

## 📡 API Documentation

### Base URL
```
http://localhost:8000/api/tasks
```

### Endpoints

#### POST /api/tasks/analyze/

Analyze and sort tasks by priority.

**Query Parameters:**
- `strategy` (optional): `smart_balance` | `fastest_wins` | `high_impact` | `deadline_driven`
  - Default: `smart_balance`

**Request Body:**
```json
[
  {
    "id": 1,
    "title": "Fix login bug",
    "due_date": "2025-11-30",
    "estimated_hours": 3,
    "importance": 8,
    "dependencies": []
  }
]
```

**Response:**
```json
[
  {
    "id": 1,
    "title": "Fix login bug",
    "due_date": "2025-11-30",
    "estimated_hours": 3,
    "importance": 8,
    "dependencies": [],
    "score": 87.5,
    "explanation": "⚠️ OVERDUE | High importance | Quick win (≤2 hrs)",
    "in_cycle": false,
    "priority_level": "HIGH",
    "factor_scores": {
      "importance": 0.8,
      "urgency": 1.2,
      "effort": 0.6,
      "dependency": 0.0
    }
  }
]
```

**Status Codes:**
- 200: Success
- 400: Invalid input (malformed JSON, invalid strategy, validation errors)
- 500: Server error

#### POST /api/tasks/suggest/

Get top 3 recommended tasks.

**Request Body:** Same as `/analyze/`

**Response:**
```json
{
  "suggestions": [
    { /* task with score */ },
    { /* task with score */ },
    { /* task with score */ }
  ],
  "message": "Here are your top 3 priority tasks for today",
  "strategy": "smart_balance"
}
```

#### GET /api/tasks/health/

Health check endpoint.

**Response:**
```json
{
  "status": "ok",
  "message": "Task Analyzer API is running"
}
```

## 🧪 Testing

The test suite (`backend/tasks/tests.py`) includes 26 comprehensive tests (19 core + 7 bonus):

### Test Categories

1. **Factor Score Calculations** (7 tests)
   - Importance normalization
   - Effort scoring with quick wins
   - Urgency with overdue handling
   - Missing data handling

2. **Dependency Analysis** (4 tests)
   - Circular dependency detection
   - Transitive dependency counting
   - Dependency score normalization
   - Cycle penalty application

3. **Strategy Testing** (3 tests)
   - Fastest Wins prioritizes low effort
   - High Impact prioritizes importance
   - Deadline Driven prioritizes urgency

4. **Integration Tests** (5 tests)
   - End-to-end task sorting
   - Priority level classification
   - Explanation generation
   - Edge case handling

5. **Bonus Feature Tests** (7 tests)
   - Business day calculations (weekends, holidays)
   - Eisenhower Matrix categorization
   - Feedback submission and learning
   - Weight adjustment algorithm
   - Learned weights retrieval

### Running Specific Tests

```bash
# Run all tests
python manage.py test tasks

# Run specific test class
python manage.py test tasks.tests.ScoringAlgorithmTests

# Run specific test
python manage.py test tasks.tests.ScoringAlgorithmTests.test_circular_dependency_detection

# Verbose output
python manage.py test tasks --verbosity=2
```

### Test Coverage

The test suite covers:
- ✅ All four factor calculations
- ✅ All four strategies
- ✅ Circular dependency detection
- ✅ Overdue task handling
- ✅ Missing data scenarios
- ✅ Transitive dependencies
- ✅ Score sorting
- ✅ Priority level classification
- ✅ Explanation generation

## 🎁 Bonus Challenges

All three bonus challenges were successfully implemented:

### 1. Date Intelligence ✅

**Implementation**: Smart business day calculations that skip weekends and holidays.

**Features**:
- `is_business_day()` function checks if a date falls on a weekend (Sat/Sun) or US Federal holiday
- `calculate_business_days_until()` counts only business days between two dates
- US Federal holidays list for 2025-2026 (8 major holidays)
- Updated urgency scoring to use business days instead of calendar days
- More realistic deadline pressure - "3 days away" on Friday = Monday (1 business day)

**Impact**: Tasks due on Monday morning now show appropriate urgency on Friday afternoon, improving real-world prioritization.

**Testing**: 3 tests covering weekend detection, holiday detection, and business day counting.

### 2. Eisenhower Matrix View ✅

**Implementation**: 2D visualization categorizing tasks into four quadrants based on Dwight Eisenhower's urgent/important principle.

**Quadrants**:
- **Q1 - Do First**: Important (≥7/10) + Urgent (urgency score ≥0.5) - Red gradient
- **Q2 - Schedule**: Important + Not Urgent - Green gradient  
- **Q3 - Delegate**: Not Important + Urgent - Yellow gradient
- **Q4 - Eliminate**: Not Important + Not Urgent - Gray gradient

**Features**:
- Backend: `POST /api/tasks/matrix/` endpoint with quadrant categorization logic
- Frontend: Beautiful 2×2 grid layout with color-coded quadrants
- View toggle: Seamlessly switch between List View and Matrix View
- Summary statistics showing task counts per quadrant
- Responsive design that adapts to screen size

**Impact**: Provides strategic overview helping users focus on important work vs. firefighting urgent-but-unimportant tasks.

**Testing**: 1 comprehensive test validating quadrant categorization logic.

### 3. Learning System ✅

**Implementation**: Machine learning system that adapts strategy weights based on user feedback.

**Architecture**:
- **Database**: `UserPreference` model stores feedback (task_id, was_helpful, timestamp, strategy_used, learned_weights)
- **Endpoints**: 
  - `POST /api/tasks/feedback/` - Submit 👍/👎 feedback
  - `GET /api/tasks/learned-weights/` - Retrieve adjusted weights
- **Algorithm**: Gradient descent-inspired weight adjustment
  - Learning rate: 0.05 (5% adjustment per feedback)
  - Increases weights for factors in helpful tasks
  - Decreases weights for factors in unhelpful tasks
  - Normalizes to ensure weights sum to 1.0
  - Requires minimum 5 feedbacks before adjusting

**Frontend Features**:
- 👍/👎 buttons on each task in results table
- "View Learned Weights" button showing visual weight distribution
- Modal with progress bars displaying factor percentages
- Success notifications showing feedback count

**Impact**: System becomes personalized to individual work styles - someone who always completes suggested "quick wins" will see Effort weight increase over time.

**Testing**: 3 tests covering feedback submission, weight retrieval, and algorithm validation.

### Time Investment

| Bonus Feature | Time Spent | Complexity |
|---------------|------------|------------|
| Date Intelligence | 45 min | Medium |
| Eisenhower Matrix | 1.5 hr | Medium |
| Learning System | 2 hr | High |
| **Total Bonus Time** | **~4 hours** | |

### Technical Highlights

- **Business Days**: Implemented from scratch without external libraries, using Python's `datetime.weekday()` and custom holiday list
- **Matrix Categorization**: Reuses existing scoring algorithm, adds intelligent thresholding (importance ≥7, urgency ≥0.5)
- **Learning Algorithm**: Simple but effective gradient-based approach, could be extended to full neural network
- **Database Migrations**: Properly versioned with Django migrations for UserPreference model
- **Comprehensive Testing**: 7 additional tests ensuring bonus features work correctly

## ⏱️ Time Breakdown

Approximate time spent on each section:

| Section | Time | Details |
|---------|------|---------|
| **Project Setup** | 20 min | Django setup, virtual env, project structure |
| **Algorithm Design** | 45 min | Designing scoring logic, weights, edge cases |
| **Backend Implementation** | 1.5 hr | Models, serializers, views, URL routing |
| **Scoring Algorithm** | 1 hr | Implementing scoring.py with cycle detection |
| **Frontend HTML/CSS** | 1 hr | Building responsive UI, forms, results display |
| **Frontend JavaScript** | 1 hr | API integration, event handling, dynamic rendering |
| **Unit Tests** | 1 hr | Writing 19 core tests |
| **Documentation** | 45 min | README with algorithm explanation |
| **Testing & Debugging** | 30 min | Manual testing, fixing edge cases |
| **BONUS: Date Intelligence** | 45 min | Business day calculations, holiday list |
| **BONUS: Eisenhower Matrix** | 1.5 hr | Backend endpoint, frontend 2D grid, CSS styling |
| **BONUS: Learning System** | 2 hr | Database model, feedback API, weight algorithm, UI |
| **Bonus Tests & Docs** | 45 min | 7 additional tests, documentation updates |
| **Total** | **~12 hours** | Core: ~7.5hr, Bonus: ~4.5hr |

## 🚀 Future Improvements

### High Priority
1. **User-Configurable Weights**: Allow users to customize strategy weights via a settings panel (partially implemented via Learning System)
2. **Task Persistence**: Full CRUD operations with database storage
3. **Enhanced Date Intelligence**: 
   - ✅ Skip weekends when calculating urgency (IMPLEMENTED)
   - ✅ Consider US Federal holidays (IMPLEMENTED)
   - 🔜 Custom work schedules (e.g., 4-day work weeks)
   - 🔜 International holiday calendars

### Medium Priority
4. ✅ **Eisenhower Matrix View**: 2D visualization (IMPLEMENTED)
5. **Dependency Graph Visualization**: Interactive D3.js graph showing task relationships and cycles
6. **Task History**: Track completed tasks and scoring accuracy over time
7. ✅ **Learning System**: (IMPLEMENTED)
   - ✅ Users mark if suggestions were helpful
   - ✅ ML model adjusts weights based on feedback  
   - ✅ Personalized scoring over time
   - 🔜 Advanced ML: Neural networks, collaborative filtering
   - 🔜 A/B testing different algorithms

### Low Priority
8. **Team Collaboration**: Multi-user support with task assignment
9. **Recurring Tasks**: Templates for daily/weekly tasks
10. **Integration APIs**: Connect with Jira, Asana, Trello
11. **Mobile App**: Native iOS/Android apps
12. **Advanced Analytics**: 
    - Velocity tracking (tasks completed per week)
    - Bottleneck analysis (most-blocking tasks)
    - Burndown charts

### Technical Debt
- Add request throttling to prevent API abuse
- Implement caching for expensive dependency calculations
- Add database indexes for performance at scale
- Comprehensive API documentation with Swagger/OpenAPI
- Error tracking and logging (Sentry integration)
- CI/CD pipeline with automated testing

## 📝 Notes

- The algorithm is designed to be extensible - new factors can be added easily
- Strategy weights are intentionally distinct to demonstrate clear behavioral differences
- The 50% cycle penalty is configurable and can be adjusted based on user feedback
- Frontend validation mirrors backend validation to provide immediate feedback
- All dates are handled with timezone awareness via Django's timezone utilities

## 🙏 Acknowledgments

This project was built as a technical assessment demonstrating:
- Algorithm design and implementation
- Clean code practices
- API development with Django REST Framework
- Responsive frontend development
- Comprehensive testing
- Technical documentation

---

**Built with ❤️ using Django, Django REST Framework, and vanilla JavaScript**

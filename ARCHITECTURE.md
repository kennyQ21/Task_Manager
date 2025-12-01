# Project Architecture Diagram

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                          │
│                      (Frontend - Browser)                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────────┐   │
│  │ Input Forms │  │ JSON Import  │  │ Strategy Selector  │   │
│  └──────┬──────┘  └──────┬───────┘  └─────────┬──────────┘   │
│         │                 │                     │               │
│         └─────────────────┴─────────────────────┘               │
│                           │                                     │
│                  ┌────────▼─────────┐                          │
│                  │  script.js       │                          │
│                  │  (API Client)    │                          │
│                  └────────┬─────────┘                          │
└───────────────────────────┼─────────────────────────────────────┘
                            │
                   HTTP/JSON│(CORS Enabled)
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│                    DJANGO REST API                              │
│                   (Backend - Python)                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    URL Router                            │  │
│  │  /api/tasks/analyze/  → analyze_tasks_view             │  │
│  │  /api/tasks/suggest/  → suggest_tasks_view             │  │
│  │  /api/tasks/health/   → health_check                   │  │
│  └─────────────────────┬────────────────────────────────────┘  │
│                        │                                        │
│  ┌─────────────────────▼────────────────────────────────────┐  │
│  │                  Views Layer                            │  │
│  │  - Request validation                                   │  │
│  │  - Serialization/Deserialization                       │  │
│  │  - Error handling                                       │  │
│  └─────────────────────┬────────────────────────────────────┘  │
│                        │                                        │
│  ┌─────────────────────▼────────────────────────────────────┐  │
│  │              Scoring Algorithm (scoring.py)             │  │
│  │                                                          │  │
│  │  ┌────────────────────────────────────────────────┐    │  │
│  │  │  Step 1: Detect Circular Dependencies (DFS)   │    │  │
│  │  └───────────────────┬────────────────────────────┘    │  │
│  │                      │                                  │  │
│  │  ┌───────────────────▼────────────────────────────┐    │  │
│  │  │  Step 2: Calculate Transitive Dependencies    │    │  │
│  │  │          (Reverse Graph Traversal)            │    │  │
│  │  └───────────────────┬────────────────────────────┘    │  │
│  │                      │                                  │  │
│  │  ┌───────────────────▼────────────────────────────┐    │  │
│  │  │  Step 3: Calculate Factor Scores (0-1)        │    │  │
│  │  │   - Importance: value / 10                    │    │  │
│  │  │   - Urgency: overdue → 1.2, linear decay      │    │  │
│  │  │   - Effort: ≤2h → 1.0, inverse relationship   │    │  │
│  │  │   - Dependency: blocked_count / 5             │    │  │
│  │  └───────────────────┬────────────────────────────┘    │  │
│  │                      │                                  │  │
│  │  ┌───────────────────▼────────────────────────────┐    │  │
│  │  │  Step 4: Apply Strategy Weights               │    │  │
│  │  │   priority = Σ(weight[i] × score[i])         │    │  │
│  │  └───────────────────┬────────────────────────────┘    │  │
│  │                      │                                  │  │
│  │  ┌───────────────────▼────────────────────────────┐    │  │
│  │  │  Step 5: Apply Cycle Penalty (50%)            │    │  │
│  │  │   if in_cycle: priority *= 0.5                │    │  │
│  │  └───────────────────┬────────────────────────────┘    │  │
│  │                      │                                  │  │
│  │  ┌───────────────────▼────────────────────────────┐    │  │
│  │  │  Step 6: Scale & Sort (0-100)                 │    │  │
│  │  │   final_score = priority × 100                │    │  │
│  │  └────────────────────────────────────────────────┘    │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │                   Data Models                        │  │
│  │  Task: title, due_date, hours, importance, deps     │  │
│  └──────────────────────────────────────────────────────┘  │
│                           │                                 │
│  ┌────────────────────────▼─────────────────────────────┐  │
│  │              SQLite Database                         │  │
│  │  (Optional - used for /suggest/ endpoint)           │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## Data Flow

### Analyze Tasks Flow

```
User Input
    │
    ├─→ Manual Form
    │      └─→ JavaScript validates
    │             └─→ Adds to tasks[]
    │
    └─→ JSON Bulk
           └─→ Parse & validate
                  └─→ Merge to tasks[]
                        │
                        ▼
               Select Strategy (dropdown)
                        │
                        ▼
               Click "Analyze" Button
                        │
                        ▼
        ┌───────────────────────────────┐
        │   POST /api/tasks/analyze/    │
        │   Body: [...tasks]            │
        │   Param: ?strategy=X          │
        └───────────┬───────────────────┘
                    │
        ┌───────────▼───────────────────┐
        │   TaskInputSerializer         │
        │   Validates each task         │
        └───────────┬───────────────────┘
                    │
        ┌───────────▼───────────────────┐
        │   analyze_tasks(strategy)     │
        │                               │
        │   1. detect_cycles()          │
        │   2. calc_transitive_deps()   │
        │   3. For each task:           │
        │      - calc_importance_score  │
        │      - calc_urgency_score     │
        │      - calc_effort_score      │
        │      - calc_dependency_score  │
        │      - apply weights          │
        │      - apply cycle penalty    │
        │      - scale to 0-100         │
        │   4. Sort by score DESC       │
        └───────────┬───────────────────┘
                    │
        ┌───────────▼───────────────────┐
        │   Return JSON Response        │
        │   [{task + score + exp}, ...] │
        └───────────┬───────────────────┘
                    │
                    ▼
        JavaScript renders results
                    │
                    ├─→ Table with scores
                    ├─→ Color-coded priorities
                    ├─→ Explanations
                    └─→ Cycle warnings
```

## Component Interaction

```
┌─────────────────┐
│   index.html    │  User Interface Structure
├─────────────────┤
│ - Input forms   │
│ - Results area  │
│ - Strategy sel. │
└────────┬────────┘
         │
         │ Styled by
         ▼
┌─────────────────┐
│   styles.css    │  Visual Design
├─────────────────┤
│ - Responsive    │
│ - Color codes   │
│ - Animations    │
└─────────────────┘
         ▲
         │ Manipulated by
         │
┌────────┴────────┐
│   script.js     │  Business Logic
├─────────────────┤
│ - Event handlers│────────┐
│ - API calls     │        │
│ - DOM updates   │        │ Fetch API
│ - Validation    │        │
└─────────────────┘        │
                           │
                           ▼
           ┌───────────────────────────┐
           │   Django REST API         │
           │   localhost:8000          │
           └───────────────────────────┘
                           │
                           ├──→ views.py (endpoints)
                           │
                           ├──→ serializers.py (validation)
                           │
                           ├──→ scoring.py (algorithm)
                           │
                           └──→ models.py (data structure)
```

## Strategy Weight Matrix

```
┌──────────────────┬─────────────┬─────────┬────────┬──────────────┐
│   Strategy       │ Importance  │ Urgency │ Effort │ Dependencies │
├──────────────────┼─────────────┼─────────┼────────┼──────────────┤
│ Smart Balance    │    40%      │   30%   │  20%   │     10%      │
│ Fastest Wins     │    10%      │   10%   │  70%   │     10%      │
│ High Impact      │    70%      │   10%   │   0%   │     20%      │
│ Deadline Driven  │    10%      │   80%   │   0%   │     10%      │
└──────────────────┴─────────────┴─────────┴────────┴──────────────┘
```

## Algorithm Decision Tree

```
                    Start: New Task
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
   Calculate          Calculate          Calculate
   Importance         Urgency            Effort
   (value/10)         (date-based)       (hours-based)
        │                  │                  │
        │                  │                  ├─→ ≤2h? → 1.0
        │                  │                  ├─→ 3-6h? → 0.6
        │                  ├─→ Overdue? → 1.2 └─→ >6h? → 0.3
        │                  ├─→ Today? → 1.0
        │                  ├─→ 1-14d? → decay
        │                  └─→ >14d? → 0.0
        │
        └──────────────────┼──────────────────┘
                           │
                ┌──────────▼──────────┐
                │ Check Dependencies  │
                └──────────┬──────────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
   In Cycle?        Count Blocked       Apply Strategy
   │                Tasks (DFS)          Weights
   ├─ Yes → Penalty └──→ score/5        │
   └─ No  → No penalty                  │
        │                  │              │
        └──────────────────┴──────────────┘
                           │
                    ┌──────▼──────┐
                    │ Final Score │
                    │ (0-100)     │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  Classify   │
                    │  Priority   │
                    └──────┬──────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
    ≥80: HIGH        50-79: MEDIUM      <50: LOW
```

## File Dependencies

```
frontend/index.html
    ├── includes: styles.css
    └── includes: script.js
            └── calls: API endpoints

backend/manage.py
    └── runs: task_analyzer/settings.py
            ├── configures: tasks app
            └── routes to: task_analyzer/urls.py
                    └── includes: tasks/urls.py
                            ├── analyze/ → views.analyze_tasks_view
                            ├── suggest/ → views.suggest_tasks_view
                            └── health/ → views.health_check
                                    │
                                    └── uses: scoring.py
                                            ├── detect_cycles()
                                            ├── calculate_transitive_dependencies()
                                            ├── calculate_priority_score()
                                            └── analyze_tasks()

tests.py
    └── tests: scoring.py functions
            ├── Factor calculations
            ├── Cycle detection
            ├── Strategy application
            └── Integration scenarios
```

## Technology Stack

```
┌─────────────────────────────────────────────┐
│               Frontend Layer                │
├─────────────────────────────────────────────┤
│  HTML5, CSS3 (Grid, Flexbox)               │
│  Vanilla JavaScript (ES6+)                  │
│  Fetch API for async requests               │
└─────────────────────────────────────────────┘
                    ▲
                    │ HTTP/JSON
                    ▼
┌─────────────────────────────────────────────┐
│              Backend Layer                  │
├─────────────────────────────────────────────┤
│  Python 3.8+                                │
│  Django 5.2.8                               │
│  Django REST Framework 3.16                 │
│  django-cors-headers 4.9                    │
└─────────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────┐
│            Database Layer                   │
├─────────────────────────────────────────────┤
│  SQLite 3 (development)                     │
│  ORM: Django Models                         │
└─────────────────────────────────────────────┘
```

This architecture demonstrates:
✅ Clear separation of concerns
✅ RESTful API design
✅ Stateless backend processing
✅ Modular algorithm design
✅ Extensible component structure

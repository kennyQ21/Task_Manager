"""
Priority Scoring Algorithm for Task Analyzer

This module implements the core algorithm for calculating task priority scores
based on multiple weighted factors: Importance, Urgency, Effort, and Dependencies.
"""

from datetime import date, timedelta, datetime
from typing import List, Dict, Tuple, Set
from django.utils import timezone
import json
import os


# Strategy weight configurations
STRATEGY_WEIGHTS = {
    "smart_balance": {"I": 0.40, "U": 0.30, "E": 0.20, "D": 0.10},
    "fastest_wins": {"I": 0.10, "U": 0.10, "E": 0.70, "D": 0.10},
    "high_impact": {"I": 0.70, "U": 0.10, "E": 0.00, "D": 0.20},
    "deadline_driven": {"I": 0.10, "U": 0.80, "E": 0.00, "D": 0.10},
}

# US Federal Holidays for 2025-2026
HOLIDAYS = [
    date(2025, 1, 1),   # New Year's Day
    date(2025, 1, 20),  # MLK Day
    date(2025, 2, 17),  # Presidents Day
    date(2025, 5, 26),  # Memorial Day
    date(2025, 7, 4),   # Independence Day
    date(2025, 9, 1),   # Labor Day
    date(2025, 11, 27), # Thanksgiving
    date(2025, 12, 25), # Christmas
    date(2026, 1, 1),   # New Year's Day
    date(2026, 1, 19),  # MLK Day
    date(2026, 2, 16),  # Presidents Day
    date(2026, 5, 25),  # Memorial Day
    date(2026, 7, 4),   # Independence Day (observed)
    date(2026, 9, 7),   # Labor Day
    date(2026, 11, 26), # Thanksgiving
    date(2026, 12, 25), # Christmas
]


def is_business_day(check_date: date) -> bool:
    """
    Check if a date is a business day (not weekend or holiday).
    
    Args:
        check_date: Date to check
        
    Returns:
        True if business day, False if weekend or holiday
    """
    # Check if weekend (Saturday=5, Sunday=6)
    if check_date.weekday() >= 5:
        return False
    
    # Check if holiday
    if check_date in HOLIDAYS:
        return False
    
    return True


def calculate_business_days_until(target_date: date) -> int:
    """
    Calculate number of business days from today until target date.
    
    Args:
        target_date: The target due date
        
    Returns:
        Number of business days (negative if past due)
    """
    today = timezone.now().date()
    
    if target_date < today:
        # Past due - count backwards
        days = 0
        current = today - timedelta(days=1)
        while current >= target_date:
            if is_business_day(current):
                days -= 1
            current -= timedelta(days=1)
        return days
    
    # Future date - count forwards
    days = 0
    current = today
    while current < target_date:
        if is_business_day(current):
            days += 1
        current += timedelta(days=1)
    
    return days


def detect_cycles(tasks: List[Dict]) -> Set[int]:
    """
    Detect circular dependencies using DFS with recursion stack.
    
    Args:
        tasks: List of task dictionaries with 'id' and 'dependencies' fields
        
    Returns:
        Set of task IDs that are part of circular dependencies
    """
    # Build adjacency list
    task_map = {task.get('id', idx): task for idx, task in enumerate(tasks)}
    cycles = set()
    visited = set()
    rec_stack = set()
    
    def dfs(task_id: int, path: List[int]) -> bool:
        """DFS helper to detect cycles."""
        if task_id in rec_stack:
            # Found a cycle - mark all tasks in the cycle
            cycle_start = path.index(task_id)
            for tid in path[cycle_start:]:
                cycles.add(tid)
            return True
        
        if task_id in visited:
            return False
        
        visited.add(task_id)
        rec_stack.add(task_id)
        path.append(task_id)
        
        # Get task dependencies
        task = task_map.get(task_id, {})
        dependencies = task.get('dependencies', [])
        
        for dep_id in dependencies:
            if dep_id in task_map:
                if dfs(dep_id, path[:]):
                    cycles.add(task_id)
        
        rec_stack.remove(task_id)
        return False
    
    # Check all tasks
    for task in tasks:
        task_id = task.get('id', tasks.index(task))
        if task_id not in visited:
            dfs(task_id, [])
    
    return cycles


def calculate_transitive_dependencies(tasks: List[Dict]) -> Dict[int, int]:
    """
    Calculate how many tasks each task transitively blocks.
    
    Args:
        tasks: List of task dictionaries
        
    Returns:
        Dictionary mapping task_id to count of transitively blocked tasks
    """
    task_map = {task.get('id', idx): task for idx, task in enumerate(tasks)}
    
    # Build reverse dependency graph (who depends on whom)
    blocked_by = {task_id: [] for task_id in task_map.keys()}
    for task_id, task in task_map.items():
        for dep_id in task.get('dependencies', []):
            if dep_id in blocked_by:
                blocked_by[dep_id].append(task_id)
    
    # Count transitive dependencies using DFS
    transitive_count = {}
    
    def count_blocked(task_id: int, visited: Set[int]) -> int:
        """Recursively count all transitively blocked tasks."""
        if task_id in visited:
            return 0
        
        visited.add(task_id)
        count = len(blocked_by.get(task_id, []))
        
        for blocked_task in blocked_by.get(task_id, []):
            count += count_blocked(blocked_task, visited)
        
        return count
    
    for task_id in task_map.keys():
        transitive_count[task_id] = count_blocked(task_id, set())
    
    return transitive_count


def calculate_importance_score(importance: int) -> float:
    """
    Calculate normalized importance score (0-1).
    
    Args:
        importance: User-provided importance rating (1-10)
        
    Returns:
        Normalized score between 0 and 1
    """
    return importance / 10.0


def calculate_effort_score(estimated_hours: int) -> float:
    """
    Calculate normalized effort score (0-1).
    Lower effort gets higher score (inverse relationship).
    
    Args:
        estimated_hours: Estimated hours to complete the task
        
    Returns:
        Normalized score between 0 and 1
    """
    if estimated_hours is None or estimated_hours <= 0:
        return 0.5  # Neutral score for missing/invalid data
    
    # Quick wins get highest score
    if estimated_hours <= 2:
        return 1.0
    elif estimated_hours <= 6:
        return 0.6
    else:
        return 0.3


def calculate_urgency_score(due_date) -> float:
    """
    Calculate normalized urgency score (0-1.2) using business days.
    Past-due tasks get scores > 1.0 as a penalty/boost.
    
    Args:
        due_date: Task due date
        
    Returns:
        Normalized score, can exceed 1.0 for overdue tasks
    """
    if due_date is None:
        return 0.1  # Lowest urgency for tasks without due dates
    
    # Convert to date if datetime
    if hasattr(due_date, 'date'):
        due_date = due_date.date()
    
    # Calculate business days until due date
    business_days = calculate_business_days_until(due_date)
    
    if business_days < 0:
        # Overdue - strong boost
        return 1.2
    elif business_days <= 10:
        # Linear decay over 10 business days
        return 1.0 - (business_days / 10.0)
    else:
        # Far future
        return 0.0


def calculate_dependency_score(task_id: int, transitive_deps: Dict[int, int]) -> float:
    """
    Calculate normalized dependency score (0-1).
    Tasks that block more tasks get higher scores.
    
    Args:
        task_id: ID of the task
        transitive_deps: Dictionary of transitive dependency counts
        
    Returns:
        Normalized score between 0 and 1
    """
    blocked_count = transitive_deps.get(task_id, 0)
    # Cap at 5 blocked tasks for normalization
    return min(1.0, blocked_count / 5.0)


def calculate_priority_score(
    task: Dict,
    strategy: str = "smart_balance",
    cycles: Set[int] = None,
    transitive_deps: Dict[int, int] = None
) -> Tuple[float, str, Dict[str, float]]:
    """
    Calculate the overall priority score for a task.
    
    Args:
        task: Task dictionary with all required fields
        strategy: Scoring strategy to use
        cycles: Set of task IDs in circular dependencies
        transitive_deps: Transitive dependency counts
        
    Returns:
        Tuple of (score, explanation, factor_scores)
    """
    if cycles is None:
        cycles = set()
    if transitive_deps is None:
        transitive_deps = {}
    
    # Get strategy weights
    weights = STRATEGY_WEIGHTS.get(strategy, STRATEGY_WEIGHTS["smart_balance"])
    
    # Calculate individual factor scores
    task_id = task.get('id', 0)
    importance_score = calculate_importance_score(task.get('importance', 5))
    effort_score = calculate_effort_score(task.get('estimated_hours'))
    urgency_score = calculate_urgency_score(task.get('due_date'))
    dependency_score = calculate_dependency_score(task_id, transitive_deps)
    
    # Calculate weighted priority
    priority = (
        weights["I"] * importance_score +
        weights["U"] * urgency_score +
        weights["E"] * effort_score +
        weights["D"] * dependency_score
    )
    
    # Apply cycle penalty
    in_cycle = task_id in cycles
    if in_cycle:
        priority *= 0.5
    
    # Scale to 0-100 for readability
    final_score = priority * 100
    
    # Build explanation
    explanation_parts = []
    
    if urgency_score >= 1.0:
        explanation_parts.append("⚠️ OVERDUE")
    elif urgency_score > 0.7:
        explanation_parts.append("High urgency")
    
    if importance_score >= 0.8:
        explanation_parts.append("High importance")
    
    if effort_score >= 0.9:
        explanation_parts.append("Quick win (≤2 hrs)")
    elif effort_score >= 0.6:
        explanation_parts.append("Medium effort")
    
    blocked_count = transitive_deps.get(task_id, 0)
    if blocked_count > 0:
        explanation_parts.append(f"Blocks {blocked_count} task{'s' if blocked_count != 1 else ''}")
    
    if in_cycle:
        explanation_parts.append("⚠️ In circular dependency")
    
    if not explanation_parts:
        explanation_parts.append("Standard priority")
    
    explanation = " | ".join(explanation_parts)
    
    # Store factor scores for transparency
    factor_scores = {
        "importance": importance_score,
        "urgency": urgency_score,
        "effort": effort_score,
        "dependency": dependency_score
    }
    
    return final_score, explanation, factor_scores


def analyze_tasks(tasks: List[Dict], strategy: str = "smart_balance") -> List[Dict]:
    """
    Analyze and score a list of tasks, returning them sorted by priority.
    
    Args:
        tasks: List of task dictionaries
        strategy: Scoring strategy to use
        
    Returns:
        List of tasks with scores, sorted by priority (highest first)
    """
    # Assign IDs if not present
    for idx, task in enumerate(tasks):
        if 'id' not in task or task['id'] is None:
            task['id'] = idx + 1
    
    # Detect circular dependencies
    cycles = detect_cycles(tasks)
    
    # Calculate transitive dependencies
    transitive_deps = calculate_transitive_dependencies(tasks)
    
    # Score each task
    scored_tasks = []
    for task in tasks:
        score, explanation, factor_scores = calculate_priority_score(
            task, strategy, cycles, transitive_deps
        )
        
        scored_task = {
            **task,
            'score': round(score, 2),
            'explanation': explanation,
            'in_cycle': task.get('id') in cycles,
            'factor_scores': factor_scores
        }
        
        # Add priority level
        if score >= 80:
            scored_task['priority_level'] = 'HIGH'
        elif score >= 50:
            scored_task['priority_level'] = 'MEDIUM'
        else:
            scored_task['priority_level'] = 'LOW'
        
        scored_tasks.append(scored_task)
    
    # Sort by score (highest first)
    scored_tasks.sort(key=lambda x: x['score'], reverse=True)
    
    return scored_tasks


def suggest_top_tasks(tasks: List[Dict], count: int = 3) -> List[Dict]:
    """
    Suggest the top tasks to work on, filtering out blocked tasks.
    
    Args:
        tasks: List of task dictionaries
        count: Number of tasks to suggest
        
    Returns:
        List of top priority unblocked tasks
    """
    # Analyze with smart_balance strategy
    scored_tasks = analyze_tasks(tasks, "smart_balance")
    
    # Build set of completed task IDs (for now, assume all tasks are incomplete)
    # In a real app, this would check task status
    task_ids = {task.get('id') for task in tasks}
    
    # Filter out blocked tasks (tasks with uncompleted dependencies)
    unblocked_tasks = []
    for task in scored_tasks:
        dependencies = task.get('dependencies', [])
        # Check if all dependencies exist and are "completed"
        # For this implementation, we consider a task unblocked if deps are empty
        # or if we want to include tasks with deps, we keep them
        # Let's filter only if dependencies reference non-existent tasks
        has_blocking_deps = any(dep_id in task_ids for dep_id in dependencies)
        
        # For suggestion, include tasks with no dependencies or all deps resolved
        # Since we don't track completion, we'll prioritize tasks with fewer deps
        if not dependencies or not has_blocking_deps:
            unblocked_tasks.append(task)
    
    return unblocked_tasks[:count]


def adjust_weights_from_feedback(strategy: str, feedbacks: List[Dict]) -> Dict[str, float]:
    """
    Adjust strategy weights based on user feedback using a simple learning algorithm.
    
    Algorithm:
    - Increase weights for factors that were present in helpful tasks
    - Decrease weights for factors in non-helpful tasks
    - Apply small incremental changes (learning rate = 0.05)
    - Normalize to ensure weights sum to 1.0
    
    Args:
        strategy: The strategy to adjust weights for
        feedbacks: List of feedback dictionaries with 'was_helpful' and factor scores
        
    Returns:
        Adjusted weight dictionary
    """
    if not feedbacks:
        return STRATEGY_WEIGHTS.get(strategy, STRATEGY_WEIGHTS["smart_balance"])
    
    # Start with base weights
    weights = STRATEGY_WEIGHTS.get(strategy, STRATEGY_WEIGHTS["smart_balance"]).copy()
    learning_rate = 0.05
    
    # Count helpful vs unhelpful feedback
    helpful_count = sum(1 for f in feedbacks if f.get('was_helpful'))
    unhelpful_count = len(feedbacks) - helpful_count
    
    if helpful_count == 0 and unhelpful_count == 0:
        return weights
    
    # Adjust weights based on feedback patterns
    adjustments = {'I': 0.0, 'U': 0.0, 'E': 0.0, 'D': 0.0}
    
    for feedback in feedbacks:
        factor_scores = feedback.get('factor_scores', {})
        was_helpful = feedback.get('was_helpful', False)
        
        # Calculate which factors were strong in this task
        for factor, score in factor_scores.items():
            if score > 0.6:  # Strong factor
                if was_helpful:
                    adjustments[factor] += learning_rate
                else:
                    adjustments[factor] -= learning_rate
    
    # Apply adjustments
    for factor in weights.keys():
        weights[factor] = max(0.0, weights[factor] + adjustments.get(factor, 0.0))
    
    # Normalize to sum to 1.0
    total = sum(weights.values())
    if total > 0:
        weights = {k: v / total for k, v in weights.items()}
    
    return weights

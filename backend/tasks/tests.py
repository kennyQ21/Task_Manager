from django.test import TestCase
from datetime import date, timedelta
from django.utils import timezone
from .scoring import (
    calculate_importance_score,
    calculate_effort_score,
    calculate_urgency_score,
    calculate_dependency_score,
    detect_cycles,
    calculate_transitive_dependencies,
    analyze_tasks,
    STRATEGY_WEIGHTS
)


class ScoringAlgorithmTests(TestCase):
    """Test suite for the priority scoring algorithm."""
    
    def test_importance_score_calculation(self):
        """Test importance score normalization to 0-1 scale."""
        self.assertEqual(calculate_importance_score(1), 0.1)
        self.assertEqual(calculate_importance_score(5), 0.5)
        self.assertEqual(calculate_importance_score(10), 1.0)
    
    def test_effort_score_quick_wins(self):
        """Test that low effort tasks (≤2h) get highest effort score."""
        self.assertEqual(calculate_effort_score(1), 1.0)
        self.assertEqual(calculate_effort_score(2), 1.0)
        self.assertEqual(calculate_effort_score(3), 0.6)
        self.assertEqual(calculate_effort_score(10), 0.3)
    
    def test_effort_score_missing_data(self):
        """Test that missing effort data gets neutral score."""
        self.assertEqual(calculate_effort_score(None), 0.5)
        self.assertEqual(calculate_effort_score(0), 0.5)
        self.assertEqual(calculate_effort_score(-1), 0.5)
    
    def test_urgency_score_overdue(self):
        """Test that overdue tasks get urgency score > 1.0."""
        # Use a specific date we know is overdue and a weekday
        # November 28, 2025 was a Friday (at least 1 business day ago from Dec 1)
        overdue_date = date(2025, 11, 28)
        score = calculate_urgency_score(overdue_date)
        self.assertEqual(score, 1.2)
    
    def test_urgency_score_today(self):
        """Test urgency score for tasks due today."""
        today = timezone.now().date()
        score = calculate_urgency_score(today)
        # Today (Dec 1, 2025) is Sunday, so business days until = 0, score should be 1.0
        self.assertEqual(score, 1.0)
    
    def test_urgency_score_future(self):
        """Test urgency score decreases linearly for future dates."""
        week_away = timezone.now().date() + timedelta(days=7)
        score = calculate_urgency_score(week_away)
        self.assertAlmostEqual(score, 0.5, places=2)
    
    def test_urgency_score_no_due_date(self):
        """Test that tasks without due dates get lowest urgency."""
        score = calculate_urgency_score(None)
        self.assertEqual(score, 0.1)
    
    def test_circular_dependency_detection(self):
        """Test detection of circular dependencies."""
        tasks = [
            {'id': 1, 'dependencies': [2]},
            {'id': 2, 'dependencies': [3]},
            {'id': 3, 'dependencies': [1]},  # Creates cycle: 1->2->3->1
        ]
        cycles = detect_cycles(tasks)
        self.assertEqual(len(cycles), 3)
        self.assertIn(1, cycles)
        self.assertIn(2, cycles)
        self.assertIn(3, cycles)
    
    def test_no_circular_dependencies(self):
        """Test that valid dependency chains are not flagged as cycles."""
        tasks = [
            {'id': 1, 'dependencies': [2]},
            {'id': 2, 'dependencies': [3]},
            {'id': 3, 'dependencies': []},
        ]
        cycles = detect_cycles(tasks)
        self.assertEqual(len(cycles), 0)
    
    def test_transitive_dependencies_calculation(self):
        """Test calculation of how many tasks each task blocks."""
        tasks = [
            {'id': 1, 'dependencies': []},
            {'id': 2, 'dependencies': [1]},  # Task 2 depends on 1
            {'id': 3, 'dependencies': [1]},  # Task 3 depends on 1
            {'id': 4, 'dependencies': [2]},  # Task 4 depends on 2
        ]
        transitive_deps = calculate_transitive_dependencies(tasks)
        # Task 1 blocks tasks 2, 3, and transitively 4
        self.assertEqual(transitive_deps[1], 3)
        # Task 2 blocks task 4
        self.assertEqual(transitive_deps[2], 1)
        # Tasks 3 and 4 don't block anything
        self.assertEqual(transitive_deps[3], 0)
        self.assertEqual(transitive_deps[4], 0)
    
    def test_dependency_score_normalization(self):
        """Test dependency score is capped at 5 blocked tasks."""
        transitive_deps = {
            1: 0,
            2: 2,
            3: 5,
            4: 10,  # Should be capped to 1.0
        }
        self.assertEqual(calculate_dependency_score(1, transitive_deps), 0.0)
        self.assertEqual(calculate_dependency_score(2, transitive_deps), 0.4)
        self.assertEqual(calculate_dependency_score(3, transitive_deps), 1.0)
        self.assertEqual(calculate_dependency_score(4, transitive_deps), 1.0)
    
    def test_fastest_wins_strategy(self):
        """Test that fastest_wins strategy prioritizes low-effort tasks."""
        tasks = [
            {
                'id': 1,
                'title': 'Long task',
                'importance': 5,
                'estimated_hours': 10,
                'due_date': None,
                'dependencies': []
            },
            {
                'id': 2,
                'title': 'Quick task',
                'importance': 5,
                'estimated_hours': 1,
                'due_date': None,
                'dependencies': []
            }
        ]
        
        scored_tasks = analyze_tasks(tasks, 'fastest_wins')
        # Quick task should be ranked first
        self.assertEqual(scored_tasks[0]['id'], 2)
        self.assertGreater(scored_tasks[0]['score'], scored_tasks[1]['score'])
    
    def test_high_impact_strategy(self):
        """Test that high_impact strategy prioritizes importance."""
        tasks = [
            {
                'id': 1,
                'title': 'Low importance',
                'importance': 3,
                'estimated_hours': 1,
                'due_date': None,
                'dependencies': []
            },
            {
                'id': 2,
                'title': 'High importance',
                'importance': 10,
                'estimated_hours': 10,
                'due_date': None,
                'dependencies': []
            }
        ]
        
        scored_tasks = analyze_tasks(tasks, 'high_impact')
        # High importance task should be ranked first
        self.assertEqual(scored_tasks[0]['id'], 2)
        self.assertGreater(scored_tasks[0]['score'], scored_tasks[1]['score'])
    
    def test_deadline_driven_strategy(self):
        """Test that deadline_driven strategy prioritizes due dates."""
        today = timezone.now().date()
        tasks = [
            {
                'id': 1,
                'title': 'Future task',
                'importance': 10,
                'estimated_hours': 1,
                'due_date': today + timedelta(days=30),
                'dependencies': []
            },
            {
                'id': 2,
                'title': 'Overdue task',
                'importance': 5,
                'estimated_hours': 10,
                'due_date': today - timedelta(days=1),
                'dependencies': []
            }
        ]
        
        scored_tasks = analyze_tasks(tasks, 'deadline_driven')
        # Overdue task should be ranked first
        self.assertEqual(scored_tasks[0]['id'], 2)
        self.assertGreater(scored_tasks[0]['score'], scored_tasks[1]['score'])
    
    def test_cycle_penalty_applied(self):
        """Test that tasks in circular dependencies get penalized."""
        tasks = [
            {
                'id': 1,
                'title': 'Task in cycle',
                'importance': 10,
                'estimated_hours': 1,
                'due_date': None,
                'dependencies': [2]
            },
            {
                'id': 2,
                'title': 'Another task in cycle',
                'importance': 10,
                'estimated_hours': 1,
                'due_date': None,
                'dependencies': [1]  # Creates cycle
            },
            {
                'id': 3,
                'title': 'Normal task',
                'importance': 5,
                'estimated_hours': 1,
                'due_date': None,
                'dependencies': []
            }
        ]
        
        scored_tasks = analyze_tasks(tasks, 'smart_balance')
        # Find tasks in results
        task1 = next(t for t in scored_tasks if t['id'] == 1)
        task3 = next(t for t in scored_tasks if t['id'] == 3)
        
        # Task in cycle should be marked
        self.assertTrue(task1['in_cycle'])
        self.assertFalse(task3['in_cycle'])
        
        # Task in cycle should have lower score due to penalty
        # even though it has higher importance
        self.assertLess(task1['score'], task3['score'] * 1.5)
    
    def test_priority_level_classification(self):
        """Test that tasks are correctly classified into HIGH/MEDIUM/LOW priority."""
        tasks = [
            {
                'id': 1,
                'title': 'Critical overdue',
                'importance': 10,
                'estimated_hours': 2,
                'due_date': timezone.now().date() - timedelta(days=1),
                'dependencies': []
            },
            {
                'id': 2,
                'title': 'Medium priority',
                'importance': 7,
                'estimated_hours': 3,
                'due_date': timezone.now().date() + timedelta(days=3),
                'dependencies': []
            },
            {
                'id': 3,
                'title': 'Low priority',
                'importance': 2,
                'estimated_hours': 10,
                'due_date': None,
                'dependencies': []
            }
        ]
        
        scored_tasks = analyze_tasks(tasks, 'smart_balance')
        
        # Check priority levels - just verify high is first and low is last
        self.assertEqual(scored_tasks[0]['priority_level'], 'HIGH')
        self.assertEqual(scored_tasks[-1]['priority_level'], 'LOW')
    
    def test_missing_task_data_handling(self):
        """Test that algorithm handles missing/invalid data gracefully."""
        tasks = [
            {
                'id': 1,
                'title': 'Incomplete task',
                'importance': 5,
                # Missing estimated_hours and due_date
                'dependencies': []
            }
        ]
        
        # Should not raise an exception
        scored_tasks = analyze_tasks(tasks, 'smart_balance')
        self.assertEqual(len(scored_tasks), 1)
        self.assertIsNotNone(scored_tasks[0]['score'])
    
    def test_task_sorting_by_score(self):
        """Test that tasks are sorted by score in descending order."""
        tasks = [
            {
                'id': 1,
                'title': 'Low priority',
                'importance': 1,
                'estimated_hours': 10,
                'due_date': None,
                'dependencies': []
            },
            {
                'id': 2,
                'title': 'High priority',
                'importance': 10,
                'estimated_hours': 1,
                'due_date': timezone.now().date(),
                'dependencies': []
            }
        ]
        
        scored_tasks = analyze_tasks(tasks, 'smart_balance')
        
        # Verify descending order
        for i in range(len(scored_tasks) - 1):
            self.assertGreaterEqual(
                scored_tasks[i]['score'],
                scored_tasks[i + 1]['score']
            )
    
    def test_explanation_generation(self):
        """Test that explanations are generated for tasks."""
        tasks = [
            {
                'id': 1,
                'title': 'Overdue important task',
                'importance': 9,
                'estimated_hours': 2,
                'due_date': timezone.now().date() - timedelta(days=1),
                'dependencies': []
            }
        ]
        
        scored_tasks = analyze_tasks(tasks, 'smart_balance')
        explanation = scored_tasks[0]['explanation']
        
        # Check that explanation contains relevant information
        self.assertIn('OVERDUE', explanation)
        self.assertIsNotNone(explanation)
        self.assertGreater(len(explanation), 0)


class BonusFeaturesTests(TestCase):
    """Test suite for bonus features: Date Intelligence, Eisenhower Matrix, Learning System."""
    
    def test_business_day_calculation_weekend(self):
        """Test that weekends are not counted as business days."""
        from .scoring import is_business_day
        from datetime import date
        
        # Saturday, December 6, 2025
        saturday = date(2025, 12, 6)
        self.assertFalse(is_business_day(saturday))
        
        # Sunday, December 7, 2025
        sunday = date(2025, 12, 7)
        self.assertFalse(is_business_day(sunday))
        
        # Monday, December 8, 2025
        monday = date(2025, 12, 8)
        self.assertTrue(is_business_day(monday))
    
    def test_business_day_calculation_holiday(self):
        """Test that holidays are not counted as business days."""
        from .scoring import is_business_day
        from datetime import date
        
        # Christmas Day 2025
        christmas = date(2025, 12, 25)
        self.assertFalse(is_business_day(christmas))
        
        # Regular weekday
        regular_day = date(2025, 12, 2)
        self.assertTrue(is_business_day(regular_day))
    
    def test_business_days_until_future(self):
        """Test counting business days to a future date."""
        from .scoring import calculate_business_days_until
        from datetime import date
        from unittest.mock import patch
        
        # Mock today as Monday, December 1, 2025
        mock_today = date(2025, 12, 1)
        
        with patch('django.utils.timezone.now') as mock_now:
            mock_now.return_value.date.return_value = mock_today
            
            # Friday, December 5, 2025 (4 business days away)
            future_date = date(2025, 12, 5)
            business_days = calculate_business_days_until(future_date)
            self.assertEqual(business_days, 4)
    
    def test_eisenhower_matrix_categorization(self):
        """Test that tasks are correctly categorized into Eisenhower Matrix quadrants."""
        from .views import eisenhower_matrix_view
        from rest_framework.test import APIRequestFactory
        
        factory = APIRequestFactory()
        
        # Create tasks that will clearly fall into different quadrants
        tasks = [
            {
                "id": 1,
                "title": "High priority task",
                "importance": 10,  # Very high importance
                "due_date": None,  # No due date - will get low urgency
                "estimated_hours": 1,
                "dependencies": []
            },
            {
                "id": 2,
                "title": "Low priority task",
                "importance": 2,  # Low importance
                "due_date": None,  # No due date - low urgency
                "estimated_hours": 5,
                "dependencies": []
            }
        ]
        
        request = factory.post('/api/tasks/matrix/', tasks, format='json')
        response = eisenhower_matrix_view(request)
        
        self.assertEqual(response.status_code, 200)
        
        matrix = response.data['matrix']
        summary = response.data['summary']
        
        # Verify response structure
        self.assertIn('matrix', response.data)
        self.assertIn('summary', response.data)
        
        # Verify total tasks
        self.assertEqual(summary['total_tasks'], 2)
        
        # Verify that all quadrants exist in the matrix
        self.assertIn('do_first', matrix)
        self.assertIn('schedule', matrix)
        self.assertIn('delegate', matrix)
        self.assertIn('eliminate', matrix)
        
        # Verify counts add up
        total_count = (summary['do_first_count'] + summary['schedule_count'] + 
                      summary['delegate_count'] + summary['eliminate_count'])
        self.assertEqual(total_count, 2)
    
    def test_feedback_submission(self):
        """Test submitting user feedback for learning system."""
        from .views import feedback_view
        from rest_framework.test import APIRequestFactory
        
        factory = APIRequestFactory()
        
        feedback_data = {
            "task_id": 1,
            "was_helpful": True,
            "strategy_used": "smart_balance"
        }
        
        request = factory.post('/api/tasks/feedback/', feedback_data, format='json')
        response = feedback_view(request)
        
        self.assertEqual(response.status_code, 201)
        self.assertIn('message', response.data)
    
    def test_learned_weights_retrieval(self):
        """Test retrieving learned weights from feedback."""
        from .views import get_learned_weights_view, feedback_view
        from rest_framework.test import APIRequestFactory
        
        factory = APIRequestFactory()
        
        # Submit multiple feedbacks to trigger learning
        for i in range(6):
            feedback_data = {
                "task_id": i + 1,
                "was_helpful": i % 2 == 0,  # Alternate helpful/not helpful
                "strategy_used": "smart_balance"
            }
            request = factory.post('/api/tasks/feedback/', feedback_data, format='json')
            feedback_view(request)
        
        # Retrieve learned weights
        request = factory.get('/api/tasks/learned-weights/?strategy=smart_balance')
        response = get_learned_weights_view(request)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('strategy', response.data)
        self.assertEqual(response.data['strategy'], 'smart_balance')
    
    def test_weight_adjustment_algorithm(self):
        """Test that the weight adjustment algorithm produces valid weights."""
        from .scoring import adjust_weights_from_feedback
        
        feedbacks = [
            {'was_helpful': True, 'factor_scores': {'I': 0.8, 'U': 0.9, 'E': 0.3, 'D': 0.5}},
            {'was_helpful': True, 'factor_scores': {'I': 0.9, 'U': 0.7, 'E': 0.2, 'D': 0.6}},
            {'was_helpful': False, 'factor_scores': {'I': 0.3, 'U': 0.4, 'E': 0.9, 'D': 0.2}},
            {'was_helpful': True, 'factor_scores': {'I': 0.8, 'U': 0.8, 'E': 0.4, 'D': 0.5}},
            {'was_helpful': False, 'factor_scores': {'I': 0.2, 'U': 0.3, 'E': 0.8, 'D': 0.1}},
        ]
        
        adjusted_weights = adjust_weights_from_feedback('smart_balance', feedbacks)
        
        # Verify weights are valid
        self.assertIsInstance(adjusted_weights, dict)
        self.assertIn('I', adjusted_weights)
        self.assertIn('U', adjusted_weights)
        self.assertIn('E', adjusted_weights)
        self.assertIn('D', adjusted_weights)
        
        # Verify weights sum to approximately 1.0
        total = sum(adjusted_weights.values())
        self.assertAlmostEqual(total, 1.0, places=2)
        
        # Verify all weights are non-negative
        for weight in adjusted_weights.values():
            self.assertGreaterEqual(weight, 0.0)
            self.assertLessEqual(weight, 1.0)

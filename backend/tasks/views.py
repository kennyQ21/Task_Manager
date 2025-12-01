from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .serializers import TaskInputSerializer, TaskScoreSerializer, FeedbackSerializer
from .scoring import analyze_tasks, suggest_top_tasks, adjust_weights_from_feedback
from .models import UserPreference


@api_view(['POST'])
def analyze_tasks_view(request):
    """
    POST /api/tasks/analyze/
    
    Accepts a list of tasks and returns them sorted by priority score.
    Query params:
        - strategy: Scoring strategy (smart_balance, fastest_wins, high_impact, deadline_driven)
    
    Request body:
        [
            {
                "title": "Fix login bug",
                "due_date": "2025-11-30",
                "estimated_hours": 3,
                "importance": 8,
                "dependencies": []
            },
            ...
        ]
    
    Response:
        [
            {
                "id": 1,
                "title": "Fix login bug",
                "due_date": "2025-11-30",
                "estimated_hours": 3,
                "importance": 8,
                "dependencies": [],
                "score": 87.5,
                "explanation": "⚠️ OVERDUE | High importance",
                "in_cycle": false,
                "priority_level": "HIGH"
            },
            ...
        ]
    """
    # Get strategy from query params
    strategy = request.query_params.get('strategy', 'smart_balance')
    
    # Validate strategy
    valid_strategies = ['smart_balance', 'fastest_wins', 'high_impact', 'deadline_driven']
    if strategy not in valid_strategies:
        return Response(
            {'error': f'Invalid strategy. Must be one of: {", ".join(valid_strategies)}'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate input data
    if not isinstance(request.data, list):
        return Response(
            {'error': 'Request body must be a list of tasks'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Serialize and validate each task
    serializer = TaskInputSerializer(data=request.data, many=True)
    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid task data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Analyze tasks
    try:
        tasks = serializer.validated_data
        scored_tasks = analyze_tasks(tasks, strategy)
        
        return Response(scored_tasks, status=status.HTTP_200_OK)
    
    except Exception as e:
        return Response(
            {'error': f'Error analyzing tasks: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def suggest_tasks_view(request):
    """
    POST /api/tasks/suggest/
    
    Returns the top 3 tasks the user should work on, with explanations.
    Uses the smart_balance strategy by default.
    
    Request body: Same as analyze endpoint
    
    Response:
        {
            "suggestions": [
                {
                    "id": 1,
                    "title": "Fix login bug",
                    "score": 87.5,
                    "explanation": "⚠️ OVERDUE | High importance",
                    ...
                }
            ],
            "message": "Here are your top 3 priority tasks for today"
        }
    """
    # Validate input data
    if not isinstance(request.data, list):
        return Response(
            {'error': 'Request body must be a list of tasks'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Serialize and validate each task
    serializer = TaskInputSerializer(data=request.data, many=True)
    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid task data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Get suggestions
    try:
        tasks = serializer.validated_data
        top_tasks = suggest_top_tasks(tasks, count=3)
        
        return Response({
            'suggestions': top_tasks,
            'message': f'Here are your top {len(top_tasks)} priority tasks for today',
            'strategy': 'smart_balance'
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        return Response(
            {'error': f'Error generating suggestions: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def health_check(request):
    """Simple health check endpoint."""
    return Response({'status': 'ok', 'message': 'Task Analyzer API is running'})


@api_view(['POST'])
def eisenhower_matrix_view(request):
    """
    POST /api/tasks/matrix/
    
    Categorizes tasks into Eisenhower Matrix quadrants based on importance and urgency.
    
    Quadrants:
    - Do First (Q1): High Importance + High Urgency
    - Schedule (Q2): High Importance + Low Urgency  
    - Delegate (Q3): Low Importance + High Urgency
    - Eliminate (Q4): Low Importance + Low Urgency
    
    Thresholds:
    - High Importance: importance >= 7
    - High Urgency: urgency_score >= 0.5
    
    Request body: Same as analyze endpoint
    
    Response:
        {
            "matrix": {
                "do_first": [...],      # Q1: Important + Urgent
                "schedule": [...],      # Q2: Important + Not Urgent
                "delegate": [...],      # Q3: Not Important + Urgent
                "eliminate": [...]      # Q4: Not Important + Not Urgent
            },
            "summary": {
                "do_first_count": 3,
                "schedule_count": 2,
                "delegate_count": 1,
                "eliminate_count": 1
            }
        }
    """
    # Validate input data
    if not isinstance(request.data, list):
        return Response(
            {'error': 'Request body must be a list of tasks'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Serialize and validate each task
    serializer = TaskInputSerializer(data=request.data, many=True)
    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid task data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Analyze tasks first to get scores
    try:
        tasks = serializer.validated_data
        scored_tasks = analyze_tasks(tasks, strategy='smart_balance')
        
        # Categorize into quadrants
        matrix = {
            'do_first': [],    # Q1: Important + Urgent
            'schedule': [],    # Q2: Important + Not Urgent
            'delegate': [],    # Q3: Not Important + Urgent
            'eliminate': []    # Q4: Not Important + Not Urgent
        }
        
        for task in scored_tasks:
            importance = task.get('importance', 0)
            urgency_score = task.get('factor_scores', {}).get('U', 0)
            
            is_important = importance >= 7
            is_urgent = urgency_score >= 0.5
            
            if is_important and is_urgent:
                matrix['do_first'].append(task)
            elif is_important and not is_urgent:
                matrix['schedule'].append(task)
            elif not is_important and is_urgent:
                matrix['delegate'].append(task)
            else:
                matrix['eliminate'].append(task)
        
        # Calculate summary counts
        summary = {
            'do_first_count': len(matrix['do_first']),
            'schedule_count': len(matrix['schedule']),
            'delegate_count': len(matrix['delegate']),
            'eliminate_count': len(matrix['eliminate']),
            'total_tasks': len(scored_tasks)
        }
        
        return Response({
            'matrix': matrix,
            'summary': summary
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        return Response(
            {'error': f'Error categorizing tasks: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def feedback_view(request):
    """
    POST /api/tasks/feedback/
    
    Record user feedback on task suggestions to improve future recommendations.
    
    Request body:
        {
            "task_id": 1,
            "was_helpful": true,
            "strategy_used": "smart_balance"
        }
    
    Response:
        {
            "message": "Feedback recorded successfully",
            "learned_weights": {
                "I": 0.42,
                "U": 0.28,
                ...
            }
        }
    """
    # Validate input
    serializer = FeedbackSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {'error': 'Invalid feedback data', 'details': serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Save feedback
        feedback = serializer.save()
        
        # Get recent feedback for this strategy (last 20 entries)
        strategy = request.data.get('strategy_used', 'smart_balance')
        recent_feedbacks = UserPreference.objects.filter(
            strategy_used=strategy
        ).order_by('-timestamp')[:20]
        
        # Convert to list of dicts with factor scores
        feedback_data = []
        for fb in recent_feedbacks:
            # Note: In a real implementation, we'd need to store factor_scores
            # For now, we'll use a simplified approach
            feedback_data.append({
                'was_helpful': fb.was_helpful,
                'factor_scores': fb.learned_weights or {}
            })
        
        # Calculate adjusted weights
        if len(feedback_data) >= 5:  # Need at least 5 feedbacks to adjust
            adjusted_weights = adjust_weights_from_feedback(strategy, feedback_data)
            
            # Store adjusted weights in the most recent feedback
            feedback.learned_weights = adjusted_weights
            feedback.save()
            
            return Response({
                'message': 'Feedback recorded successfully',
                'learned_weights': adjusted_weights,
                'feedback_count': len(feedback_data)
            }, status=status.HTTP_201_CREATED)
        else:
            return Response({
                'message': 'Feedback recorded successfully',
                'note': f'Need {5 - len(feedback_data)} more feedbacks to start learning',
                'feedback_count': len(feedback_data)
            }, status=status.HTTP_201_CREATED)
    
    except Exception as e:
        return Response(
            {'error': f'Error recording feedback: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def get_learned_weights_view(request):
    """
    GET /api/tasks/learned-weights/?strategy=smart_balance
    
    Retrieve the learned weights for a specific strategy.
    
    Response:
        {
            "strategy": "smart_balance",
            "weights": {
                "I": 0.42,
                "U": 0.28,
                "E": 0.18,
                "D": 0.12
            },
            "feedback_count": 15
        }
    """
    strategy = request.query_params.get('strategy', 'smart_balance')
    
    # Get most recent feedback with learned weights
    latest_feedback = UserPreference.objects.filter(
        strategy_used=strategy,
        learned_weights__isnull=False
    ).first()
    
    if latest_feedback and latest_feedback.learned_weights:
        feedback_count = UserPreference.objects.filter(
            strategy_used=strategy
        ).count()
        
        return Response({
            'strategy': strategy,
            'weights': latest_feedback.learned_weights,
            'feedback_count': feedback_count
        }, status=status.HTTP_200_OK)
    else:
        return Response({
            'strategy': strategy,
            'weights': None,
            'message': 'No learned weights available yet',
            'feedback_count': 0
        }, status=status.HTTP_200_OK)

from django.urls import path
from . import views

urlpatterns = [
    path('analyze/', views.analyze_tasks_view, name='analyze_tasks'),
    path('suggest/', views.suggest_tasks_view, name='suggest_tasks'),
    path('matrix/', views.eisenhower_matrix_view, name='eisenhower_matrix'),
    path('feedback/', views.feedback_view, name='feedback'),
    path('learned-weights/', views.get_learned_weights_view, name='learned_weights'),
    path('health/', views.health_check, name='health_check'),
]

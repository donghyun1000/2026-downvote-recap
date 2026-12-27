from django.urls import path

from . import views

urlpatterns = [
    path('games/', views.GameList.as_view()),
    path('games/<int:appid>/daily/', views.DailyStats.as_view()),
    path('games/<int:appid>/periods/', views.PeriodStats.as_view()),
    path('games/<int:appid>/attributes/', views.AttributeStats.as_view()),
    path('games/<int:appid>/change/', views.ChangeStats.as_view()),
    path('games/<int:appid>/reviews/', views.ReviewList.as_view()),
    path('attributes/', views.AttributeList.as_view()),
    path('runs/', views.RunList.as_view()),
    path('runs/<int:pk>/score/', views.RunScore.as_view()),
]

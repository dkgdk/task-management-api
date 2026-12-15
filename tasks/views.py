from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import viewsets
from django.core.cache import cache
from .models import Task
from .serializers import TaskSerializer
from rest_framework.permissions import IsAuthenticated
from .permissions import IsOwnerOrReadOnly
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.decorators import action
from .tasks import generate_task_report

@api_view(['GET'])
def hello(request):
    return Response({'message': 'Hello from Drf'})


class TaskViewSet(viewsets.ModelViewSet):
    queryset =  Task.objects.select_related('owner')
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated,IsOwnerOrReadOnly]

    filter_backends = [SearchFilter,OrderingFilter]          # Search + Ordering
    search_fields = ['title', 'owner__username']   # ?search=word — FK pe hamesha __field (Step 10 wali hi lesson!)
    ordering_fields = ['created_at', 'title']      # ?ordering=-created_at (minus = descending)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def list(self, request, *args, **kwargs):
        # cache key = query-params (?completed=&page=&search=) — list sab users ke liye same hai
        # (agar per-user data hota to request.user.id bhi key me dalna hota!)
        cache_key = f"task_list_{request.GET.urlencode()}"
        cached = cache.get(cache_key)
        if cached is not None:                  # HIT → DB gayab, seedha jawab
            return Response(cached)
        response = super().list(request, *args, **kwargs)   # MISS → DB se lao
        cache.set(cache_key, response.data, timeout=60)    # 60 sec TTL
        return response

    # ---- INVALIDATION: data badla to cached list purani ho jayegi → phenko ----
    # (pattern se saari task_list_* keys delete — 60s TTL hai, safety net waise bhi)
    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
        cache.delete_pattern('task_list_*')

    def perform_update(self, serializer):
        serializer.save()
        cache.delete_pattern('task_list_*')

    def perform_destroy(self, instance):
        instance.delete()
        cache.delete_pattern('task_list_*')

    def get_queryset(self):
        queryset = Task.objects.select_related('owner').all()
        completed = self.request.query_params.get('completed')
        if completed is not None:
            queryset = queryset.filter(completed=(completed == 'true'))   # string 'true'/'false' → boolean
        return queryset

    # POST /api/tasks/{id}/report/ — bhaari kaam queue me daalo, user ko TURANT 202
    @action(detail=True, methods=['post'])
    def report(self, request, pk=None):
        task = self.get_object()                     # pk se task nikali (404 khud handle)
        generate_task_report.delay(task.id)          # <- chitthi queue me, worker uthayega
        return Response(
            {'status': 'report ban rahi hai — thodi der me ready'},
            status=202,                              # 202 Accepted = "mil gayi, ho jayega"
        )
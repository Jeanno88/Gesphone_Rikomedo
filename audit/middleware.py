from .services import record
class AuditDeniedMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        response = self.get_response(request)
        if response.status_code == 403:
            match = getattr(request, 'resolver_match', None)
            record(request, 'access_denied', module='Sécurité', status='denied', description=(match.view_name if match else 'Accès refusé')[:250])
        return response

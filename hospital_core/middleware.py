class RequestLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        print(f"[REQUEST] {request.method} {request.get_full_path()}")
        return self.get_response(request)

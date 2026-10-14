from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import UserSerializer

User = get_user_model()


def tokens_for(user):
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'user': UserSerializer(user).data,
    }


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        login = (request.data.get('login') or '').strip()
        password = request.data.get('password') or ''
        if not login or not password:
            return Response(
                {'detail': 'Renseignez votre identifiant et votre mot de passe.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = (
            User.objects.filter(username__iexact=login).first()
            or User.objects.filter(email__iexact=login).first()
        )
        if user is None or not user.check_password(password) or not user.is_active:
            return Response(
                {'detail': 'Identifiants incorrects.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(tokens_for(user))


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = (request.data.get('email') or '').strip().lower()
        password = request.data.get('password') or ''
        first = (request.data.get('first_name') or '').strip()
        last = (request.data.get('last_name') or '').strip()
        year_label = (request.data.get('year_label') or '').strip()
        if not email or not password or not first or not last:
            return Response(
                {'detail': 'Nom, prénom, email et mot de passe sont requis.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            return Response({'detail': 'Un compte existe déjà avec cet email.'}, status=status.HTTP_400_BAD_REQUEST)
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=first,
            last_name=last,
            role=User.Role.STUDENT,
            year_label=year_label or '1ère année',
        )
        return Response(tokens_for(user), status=status.HTTP_201_CREATED)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        user = request.user
        for field in ('first_name', 'last_name', 'year_label', 'specialty', 'institution', 'email'):
            if field in request.data:
                setattr(user, field, (request.data.get(field) or '').strip())
        if user.email:
            user.username = user.email if user.role == User.Role.STUDENT else user.username
        password = request.data.get('password')
        if password:
            user.set_password(password)
        user.save()
        return Response(UserSerializer(user).data)

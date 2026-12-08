from rest_framework.decorators import (
    api_view,
    authentication_classes,
    throttle_classes,
)
from rest_framework.response import Response
from django.conf import settings
from bson import ObjectId
from bson.errors import InvalidId
import jwt
from services.mongo_service import db
from rest_framework import status
from rest_framework.throttling import AnonRateThrottle
from .jwt_utils import generate_access_token


class LoginRateThrottle(AnonRateThrottle):
    scope = "login"


@api_view(["GET"])
def test_db(request):
    collections = db.list_collection_names()

    return Response({
        "message": "MongoDB connected",
        "collections": collections
    })
    
from .services import (
    register_user,
    login_user
)    

from .middleware import jwt_required

@api_view(["POST"])
def register(request):
    username = request.data.get("username")
    email = request.data.get("email")
    password = request.data.get("password")
    
    # Validate input fields
    if not username or not email or not password:
        return Response(
            {"error": "All fields are required"},
            status=status.HTTP_400_BAD_REQUEST
        )
        
        
    # Call the service function to register the user
    result = register_user(username, email, password)
    
    if "error" in result:
        return Response(
            result,
            status=status.HTTP_400_BAD_REQUEST
        )    
        
    return Response(
        result,
        status=status.HTTP_201_CREATED
    )        
    
    
    
@api_view(["POST"])
@throttle_classes([LoginRateThrottle])
def login(request):
    email = request.data.get("email")
    password = request.data.get("password")
    
    if not email or not password:
        return Response(
            {"error": "Email and password are required"},
            status=status.HTTP_400_BAD_REQUEST
        )
        
    result = login_user(email, password)
    
    if "error" in result:
        return Response(
            result,
            status=status.HTTP_401_UNAUTHORIZED
        ) 
           
    return Response(
        result,
        status=status.HTTP_200_OK
    )    


@api_view(["POST"])
@authentication_classes([])
def refresh_access_token(request):
    refresh_token = request.data.get("refresh_token")
    if not refresh_token:
        return Response(
            {"error": "Refresh token is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        payload = jwt.decode(
            refresh_token,
            settings.JWT_SECRET_KEY,
            algorithms=["HS256"]
        )
        if payload.get("type") != "refresh":
            raise jwt.InvalidTokenError("Refresh token required")
        user_id = ObjectId(payload["user_id"])
    except (jwt.InvalidTokenError, KeyError, TypeError, InvalidId):
        return Response(
            {"error": "Invalid refresh token"},
            status=status.HTTP_401_UNAUTHORIZED
        )

    if not db["users"].find_one({"_id": user_id}, {"_id": 1}):
        return Response(
            {"error": "User not found"},
            status=status.HTTP_401_UNAUTHORIZED
        )

    return Response(
        {"access_token": generate_access_token(user_id)},
        status=status.HTTP_200_OK
    )
    
    
@api_view(["GET"])
@authentication_classes([])
@jwt_required
def current_user(request):
    user = request.user

    return Response({
        "user_id": str(user["_id"]),
        "username": user["username"],
        "email": user["email"]
    })    
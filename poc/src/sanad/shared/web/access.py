"""Runs before a controller: who is calling, are they allowed here, and are they calling too often?"""
import hmac

from fastapi import APIRouter, Header, HTTPException, Request

from ..config import Settings
from ..security.tokens import CUSTOMER, Identity, make_token, verify_token


def signed_in_customer(request: Request, x_token: str = Header()) -> Identity:
    identity = verify_token(x_token, request.app.state.settings.secret)
    if identity is None:
        raise HTTPException(401, "Please sign in again")
    if identity.role != CUSTOMER:
        raise HTTPException(403, "Only customers can use this")
    check_rate(request, identity)
    return identity


def check_rate(request: Request, identity: Identity) -> None:
    if not request.app.state.rate_limiter.allow(f"{identity.role}:{identity.id}"):
        raise HTTPException(429, "Too many messages. Please wait a minute")


def demo_sign_in(settings: Settings) -> APIRouter:
    """Demo only: hands out customer tokens. The shop's real sign-in would replace it."""
    router = APIRouter(tags=["demo sign-in"])

    @router.get("/demo-token/customer/{customer_id}")
    def demo_token(customer_id: str) -> dict[str, str]:
        return {"token": make_token(Identity(CUSTOMER, customer_id), settings.secret)}
    return router


def shop_only(request: Request, x_store_key: str = Header(default="")) -> None:
    """Internal calls from the shop. Customers and staff can't make them."""
    if not hmac.compare_digest(x_store_key.encode(), request.app.state.settings.store_key.encode()):
        raise HTTPException(403, "Only the shop can use this")

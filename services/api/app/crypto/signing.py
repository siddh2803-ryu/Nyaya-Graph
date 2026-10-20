"""
NyayaGraph Ed25519 Digital Signature Engine

Implements bench key generation, message signing, and signature verification
using PyNaCl (libsodium) Ed25519, strictly per Section 8.1, 9.3 and ADM-01/02.
"""

import base64
from typing import Tuple
import nacl.encoding
import nacl.exceptions
import nacl.signing


def generate_keypair() -> Tuple[str, str]:
    """
    Generate an Ed25519 keypair.
    Returns:
        (private_key_hex, public_key_hex)
        private_key_hex: 64 hex characters (32 raw seed bytes)
        public_key_hex: 64 hex characters (32 raw public key bytes)
    """
    signing_key = nacl.signing.SigningKey.generate()
    private_key_hex = signing_key.encode(encoder=nacl.encoding.HexEncoder).decode("ascii")
    public_key_hex = signing_key.verify_key.encode(encoder=nacl.encoding.HexEncoder).decode("ascii")
    return private_key_hex, public_key_hex


def sign_message(message_bytes: bytes, private_key_hex: str) -> bytes:
    """
    Sign arbitrary message bytes with Ed25519 private key.
    Returns 64-byte raw signature.
    """
    signing_key = nacl.signing.SigningKey(private_key_hex, encoder=nacl.encoding.HexEncoder)
    signed = signing_key.sign(message_bytes)
    return signed.signature


def verify_signature(signature_bytes: bytes, message_bytes: bytes, public_key_hex: str) -> bool:
    """
    Verify Ed25519 signature against message bytes and public key hex.
    Returns True if valid, False otherwise.
    """
    try:
        verify_key = nacl.signing.VerifyKey(public_key_hex, encoder=nacl.encoding.HexEncoder)
        verify_key.verify(message_bytes, signature_bytes)
        return True
    except (nacl.exceptions.BadSignatureError, Exception):
        return False


def signature_to_base64(signature_bytes: bytes) -> str:
    """Encode raw 64-byte signature to standard Base64 string."""
    return base64.b64encode(signature_bytes).decode("ascii")


def signature_from_base64(sig_b64: str) -> bytes:
    """Decode standard Base64 signature to raw 64 bytes."""
    return base64.b64decode(sig_b64)

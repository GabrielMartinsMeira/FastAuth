"""
Rate limiter centralizado para a aplicação.

Utiliza o slowapi para proteger endpoints públicos e sensíveis
contra abuso (brute force, DDoS, criação em massa de contas).

O Limiter é configurado por IP do cliente (get_remote_address).
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

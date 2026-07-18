"""Definedge client wrapper around pyintegrate."""

from __future__ import annotations

import importlib
import os
from typing import Any

import pyotp

from config import Config

try:
	pyintegrate = importlib.import_module("pyintegrate")
except ImportError as exc:  # pragma: no cover
	raise ImportError("pyintegrate is required") from exc


class DefinedgeSession:
	def __init__(self, api_token: str | None = None, api_secret: str | None = None, totp_secret: str | None = None) -> None:
		self.api_token = api_token or Config.DEFINEDGE_API_TOKEN or os.environ.get("API_TOKEN")
		self.api_secret = api_secret or Config.DEFINEDGE_API_SECRET or os.environ.get("API_SECRET")
		self.totp_secret = totp_secret or os.environ.get("TOTP_SECRET")

		if not self.api_token or not self.api_secret or not self.totp_secret:
			raise ValueError("Definedge credentials are missing; set DEFINEDGE_API_TOKEN, DEFINEDGE_API_SECRET, and TOTP_SECRET")

		self._client: Any = pyintegrate
		self.c2i = getattr(pyintegrate, "c2i", None)
		self.data = getattr(pyintegrate, "data", None)
		self._logged_in = False

	def login(self) -> Any:
		if not self.totp_secret:
			raise ValueError("Definedge TOTP secret is missing; set TOTP_SECRET")
		otp = pyotp.TOTP(self.totp_secret).now()

		login_fn = getattr(self._client, "login", None)
		if callable(login_fn):
			result = login_fn(self.api_token, self.api_secret, otp)
		else:
			session_cls = getattr(self._client, "Session", None)
			if session_cls is None:
				raise AttributeError("pyintegrate does not expose a login function or Session class")
			result = session_cls(self.api_token, self.api_secret, otp)

		self.c2i = getattr(self._client, "c2i", self.c2i)
		self.data = getattr(self._client, "data", self.data)
		self._logged_in = True
		return result

	def ensure_logged_in(self) -> None:
		if not self._logged_in:
			self.login()


def initialize_definedge_client() -> DefinedgeSession:
	"""Initializes and returns a logged-in Definedge session wrapper."""

	print("Connecting to Definedge securely...")
	session = DefinedgeSession()
	session.login()
	return session


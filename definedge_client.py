"""Definedge client wrapper around pyintegrate."""

from __future__ import annotations

import importlib
import os
from typing import Any

import pyotp

try:
	pyintegrate = importlib.import_module("pyintegrate")
except ImportError as exc:  # pragma: no cover
	raise ImportError("pyintegrate is required") from exc


class DefinedgeSession:
	def __init__(self) -> None:
		self.api_token = os.environ["API_TOKEN"]
		self.api_secret = os.environ["API_SECRET"]
		self.totp_secret = os.environ["TOTP_SECRET"]

		self._client: Any = pyintegrate
		self.c2i = getattr(pyintegrate, "c2i", None)
		self.data = getattr(pyintegrate, "data", None)
		self._logged_in = False

	def login(self) -> Any:
		otp = pyotp.TOTP(os.environ["TOTP_SECRET"]).now()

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


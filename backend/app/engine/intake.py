"""Compatibility entry point for the intake API."""

from .api.intake import Intake, VOICE_FIELDS, clean_interview, main, make_profile, require, strings


if __name__ == "__main__":
    main()

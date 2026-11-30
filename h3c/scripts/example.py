#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compatibility shim kept from skill initialization.

Run hcl_doctor.py instead; this shim forwards to it so the template file is
not a useless placeholder.
"""
from hcl_doctor import main

if __name__ == "__main__":
    main()

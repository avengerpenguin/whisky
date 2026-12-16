#!/usr/bin/env python

import os
import sys

# Pelican loads this file from its console-script directory, which does not
# reliably put the repository root on Python's import path.
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from pelicanconf import *  # noqa: E402,F403,F401

SITEURL = "https://whisky.ninja"

# Google Analytics 4 web data stream measurement ID (property 568272791).
# Voltaire sends affiliate_click for sponsored buy links. To count it as a
# key event, mark affiliate_click in GA4 Admin > Data display > Events;
# the key-event setting is on the property, not in the site source.
GA4_MEASUREMENT_ID = "G-PZ1NCQZK9X"

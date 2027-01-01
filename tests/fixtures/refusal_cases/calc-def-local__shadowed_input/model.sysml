package Probe {private import ScalarValues::*; calc def Scale {
in attribute load_high: Real = 5.0;
attribute 'load-high': Real = load_high * 2.0;
out attribute total : Real = 'load-high' + 1.0;
} part def Rig {calc split : Scale;} part rig: Rig; }

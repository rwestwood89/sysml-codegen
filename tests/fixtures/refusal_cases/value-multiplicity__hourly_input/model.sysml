package Hourly {
    private import ScalarValues::*;
    calc def Double { in power : Real[8760] ordered; return r : Real = power * 2.0; }
    part site { calc d : Double; }
}

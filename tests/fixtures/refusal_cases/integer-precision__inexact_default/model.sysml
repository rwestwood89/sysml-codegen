package fx {
    private import ScalarValues::*;
    calc def Difference {
        in u : Integer default 9007199254740993;
        return r : Real = u - 9007199254740992;
    }
    part plant { calc result : Difference; }
}

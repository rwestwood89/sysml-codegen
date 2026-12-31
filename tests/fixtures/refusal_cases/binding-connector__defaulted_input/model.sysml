package Connection {
    private import ScalarValues::*;
    calc def Twice { in x : Real default 3.0; return r : Real = x * 2.0; }
    part plant {
        attribute amount : Real = 42.0;
        calc scale : Twice;
        bind scale.x = amount;
    }
}

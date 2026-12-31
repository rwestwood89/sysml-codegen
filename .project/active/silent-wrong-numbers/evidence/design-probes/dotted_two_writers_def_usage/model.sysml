package dw1 {
    private import ScalarValues::*;
    calc def Dbl { in a : Real; return r : Real = a * 2.0; }
    part def Host { attribute x : Real default 1.0; calc d : Dbl { in a = x; } }
    part def Outer { part inner : Host; }
    part def Outer2 :> Outer { :>> inner.x = 5.0; }
    part o : Outer2 { :>> inner.x = 6.0; }
}

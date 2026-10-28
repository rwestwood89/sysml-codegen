package s {
    private import ScalarValues::*;
    calc def Dbl { in a : Real; return r : Real = a * 2.0; }
    part def Engine { attribute power : Real default 10.0; }
    part def Car { part engine : Engine; calc d : Dbl { in a = engine.power; } }
    part car : Car {
        part :>> engine = e1;
        part e1 : Engine { :>> power = 15.0; }
    }
}

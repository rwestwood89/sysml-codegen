package dib {
    private import ScalarValues::*;
    calc def Dbl { in a : Real; return r : Real = a * 2.0; }
    part def Host { attribute x : Real default 1.0; calc d : Dbl { in a = x; } }
    part def Car { part inner : Host; }
    part def Garage { part car : Car { :>> inner.x = 3.0; } }
    part g : Garage { part :>> car { part :>> inner { :>> x = 4.0; } } }
}

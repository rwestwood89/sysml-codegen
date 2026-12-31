// Audit probe: one dotted expression reads another dotted target. Model means a.x = 16, b.x = 17; t.r = 2 * b.x = 34.
package a7 {
    private import ScalarValues::*;
    calc def Twice { in v : Real; return r : Real = 2.0 * v; }
    part def Inner { attribute x : Real default 1.0; }
    part def Host {
        attribute q : Real = 8.0;
        part a : Inner;
        part b : Inner;
        calc t : Twice { in v = b.x; }
    }
    part h : Host { :>> a.x = q * 2.0; :>> b.x = a.x + 1.0; }
}

// Re-audit probe: a rack inside a hall that is itself typed with the same members; the inner list's bare names resolve to the inner rack's own members. Inner 15 + 20 = 35; outer 1 + 2 = 3.
package b4 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server { attribute power : Real default 10.0; }
    part def Rack {
        part servers : Server[2];
        part a : Server :> servers { :>> power default 15.0; }
        part b : Server :> servers { :>> power default 20.0; }
        attribute total : Real = sum(servers.power);
    }
    part def Hall :> Rack { part inner : Rack { part :>> servers = (a, b); } }
    part hall : Hall { part :>> a { :>> power = 1.0; } part :>> b { :>> power = 2.0; } }
}

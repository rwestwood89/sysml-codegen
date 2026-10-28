// Re-audit probe: the list and the members are written in the part def; two usages override b differently. Each rack sums its own members: rack1 15 + 20 = 35, rack2 15 + 50 = 65.
package b2 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server { attribute power : Real default 10.0; }
    part def Rack {
        part servers : Server[2] = (a, b);
        part a : Server :> servers { :>> power default 15.0; }
        part b : Server :> servers { :>> power default 20.0; }
        attribute total : Real = sum(servers.power);
    }
    part rack1 : Rack;
    part rack2 : Rack { part :>> b { :>> power = 50.0; } }
}

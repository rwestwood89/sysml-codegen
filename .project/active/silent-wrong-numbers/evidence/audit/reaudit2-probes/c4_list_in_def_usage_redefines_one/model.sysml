// Re-audit probe (must not over-refuse): list written in the def; one usage redefines a. rack1 35, rack2 5 + 20 = 25.
package c4 {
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
    part rack2 : Rack { part :>> a { :>> power = 5.0; } }
}

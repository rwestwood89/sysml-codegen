// Re-audit probe (must not over-refuse): a specializing def redefines member a; the usage lists its own members by bare name. 40 + 20 = 60.
package c2 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server { attribute power : Real default 10.0; }
    part def Rack {
        part servers : Server[2];
        part a : Server :> servers { :>> power default 15.0; }
        part b : Server :> servers { :>> power default 20.0; }
        attribute total : Real = sum(servers.power);
    }
    part def Rack2 :> Rack { part :>> a { :>> power = 40.0; } }
    part rack : Rack2 { part :>> servers = (a, b); }
}

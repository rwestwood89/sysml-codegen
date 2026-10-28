package dnm {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server { attribute x : Real default 1.0; }
    part def Rack {
        part servers : Server[2];
        part a : Server :> servers;
        attribute total : Real = sum(servers.x);
    }
    part rack : Rack { :>> servers.x = 5.0; }
}

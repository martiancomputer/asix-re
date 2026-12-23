import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import java.io.PrintWriter;
public class Check108 extends GhidraScript {
    public void run() throws Exception {
        try (var out=new PrintWriter(getScriptArgs()[0])) {
            for (var r:new int[][]{{0x7c36,0x7c3c},{0x7c59,0x7c64},{0x109bf,0x109db},{0x108e5,0x108f1},{0x4541,0x455b},{0x3613,0x3626},{0x478d,0x479e},{0x8c76,0x8c87},{0x4816,0x4819},{0x8cf2,0x8cf5},{0x8f7d,0x8f80},{0x9024,0x9027},{0x904b,0x904e},{0x203b,0x206a},{0x749b,0x74ad},{0x40b1,0x40ba},{0x4141,0x414d},{0x3e28,0x3e34},{0x4079,0x4095},{0x427d,0x4295},{0x414d,0x4166},{0x3ec8,0x3ee2},{0x40eb,0x4102},{0x8d92,0x8dc5},{0x455b,0x4561},{0x31e1,0x31eb},{0x3235,0x325a},{0x33f9,0x340c},{0x3438,0x344b},{0x7481,0x749b},{0x3f71,0x3f84},{0x8cb6,0x8cce},{0x109df,0x109e6},{0x2d96,0x2dc8},{0x4894,0x48cc},{0x3556,0x35e7},{0x4a4d,0x4a6e},{0x90c5,0x90e6},{0x3213,0x3216},{0x33af,0x33b2},{0x92ae,0x92b1},{0x108f8,0x108fb},{0xc30b,0xc30f},{17761,17766},{36072,36077},{36231,36236},{36480,36485},{36725,36730},{67923,67928},{8062,8065},{37230,37233},{67934,67937},{8077,8080},{18150,18153}}) {
                int pc=r[0];
                while(pc<r[1]){
                    var a=toAddr(pc);
                    new DisassembleCommand(a,null,false).applyTo(currentProgram,monitor);
                    var i=getInstructionAt(a);
                    if(i==null) throw new IllegalStateException(a.toString());
                    out.println(a+" "+i);
                    pc+=i.getLength();
                }
                if(pc!=r[1]) throw new IllegalStateException("crossed boundary");
            }
            out.println("Boundaries verified");
        }
    }
}

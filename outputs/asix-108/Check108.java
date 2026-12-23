import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import java.io.PrintWriter;
public class Check108 extends GhidraScript {
    public void run() throws Exception {
        try (var out=new PrintWriter(getScriptArgs()[0])) {
            for (var r:new int[][]{{0x7480,0x74ad},{0x406f,0x409a},{0x4141,0x4169},{0x3f6e,0x3f89}}) {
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

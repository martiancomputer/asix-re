import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import java.io.PrintWriter;
public class Check108 extends GhidraScript {
    public void run() throws Exception {
        try (var out=new PrintWriter(getScriptArgs()[0])) {
            for (var r:new int[][]{{0x4079,0x4095},{0x3f9d,0x3fa5},{0x427d,0x4295},{0x3f71,0x3f84},{0x414d,0x4166},{0x10938,0x10950},{0x33a8,0x33b7},{0x108f1,0x108fd},{0x3ec8,0x3ee2},{0x40eb,0x4102},{0x8d9f,0x8dc5},{0x4122,0x412c}}) {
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

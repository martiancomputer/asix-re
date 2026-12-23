import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import java.io.PrintWriter;
public class Check108 extends GhidraScript {
    public void run() throws Exception {
        try (var out=new PrintWriter(getScriptArgs()[0])) {
            for (var r:new int[][]{{0x4079,0x4095},{0x427d,0x4295},{0x414d,0x4166},{0x3ec8,0x3ee2},{0x40eb,0x4102},{0x8dad,0x8dc5},{0x31e1,0x31eb},{0x3204,0x321a},{0x3253,0x3256},{0x33f9,0x340c},{0x3438,0x344b},{0x33a8,0x33b2},{0x92a7,0x92b1},{0x108f1,0x108fb},{0x2d58,0x2d8b},{0x10970,0x1098e}}) {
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

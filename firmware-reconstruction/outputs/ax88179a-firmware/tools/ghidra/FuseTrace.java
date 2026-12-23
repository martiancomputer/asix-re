import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import java.io.PrintWriter;
public class FuseTrace extends GhidraScript {
 public void run() throws Exception {
  try (var out=new PrintWriter(getScriptArgs()[0])){
   for(String pair:getScriptArgs()[1].split(",")){
    String[] v=pair.split("-");
    int p=Integer.parseInt(v[0],16),end=Integer.parseInt(v[1],16);
    out.println("# "+pair);
    while(p<end){
     var a=toAddr(p);
     new DisassembleCommand(a,null,false).applyTo(currentProgram,monitor);
     var ins=getInstructionAt(a);
     if(ins==null){out.println("unresolved "+a);break;}
     out.println(a+" "+ins);p+=ins.getLength();
    }
   }
  }
 }
}

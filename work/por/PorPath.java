import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import java.io.*;
public class PorPath extends GhidraScript {
 public void run() throws Exception {
  try (var in=new BufferedReader(new FileReader(getScriptArgs()[0]));var out=new PrintWriter(getScriptArgs()[1])){
   String line; while((line=in.readLine())!=null){
    int p=Integer.parseInt(line,16);
    var a=toAddr(p);
    if(getInstructionAt(a)==null && (getDataContaining(a)!=null || p==0xc22 || p==0x2d1f))currentProgram.getListing().clearCodeUnits(a,a.add(1),false);
    if(getInstructionAt(a)==null)new DisassembleCommand(a,null,false).applyTo(currentProgram,monitor);
    var ins=getInstructionAt(a);
    if(ins==null){out.println(line+" unresolved");continue;}
    out.printf("%05x\t%d\t%s%n",p,ins.getLength(),ins);
   }
  }
 }
}

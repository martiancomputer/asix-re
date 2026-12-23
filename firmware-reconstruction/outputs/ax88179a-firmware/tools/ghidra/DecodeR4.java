import ghidra.app.script.GhidraScript;
import ghidra.app.util.PseudoDisassembler;
import java.io.*;
import java.util.HexFormat;
import java.util.StringJoiner;
public class DecodeR4 extends GhidraScript {
 public void run() throws Exception {
    var ps = new PseudoDisassembler(currentProgram);
    var hex=HexFormat.of();
    try (var f=new PrintWriter(getScriptArgs()[0])){
      for (int n=0;n<78955;n++) {
        if((n&1023)==0) monitor.checkCancelled();
        try {
          var i=ps.disassemble(toAddr(n));
          if(i==null)continue;
          var jumps=new StringJoiner(",");
          for(var j:i.getFlows())jumps.add(Long.toHexString(j.getOffset()));
          var fall=i.getFallThrough();
          f.println(Integer.toHexString(n)+"\t"+hex.formatHex(i.getBytes())+"\t"+i.getFlowType()+"\t"+
           (fall==null?"-":Long.toHexString(fall.getOffset()))+"\t"+jumps+"\t"+i);
        } catch (ghidra.program.model.lang.InsufficientBytesException | ghidra.program.model.lang.UnknownInstructionException e){}
      }
    }
 }
}

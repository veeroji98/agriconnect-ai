import com.nimbusds.jose.util.JSONObjectUtils;
import java.io.*;
import java.util.*;
import java.util.concurrent.TimeUnit;
import static java.nio.charset.StandardCharsets.UTF_8;

final class Records {
    record View(long total,long weight,long crops,String html){}
    static String escape(Object v){
        return String.valueOf(v).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
          .replace("\"","&quot;").replace("'","&#39;").replace("@","&#64;");
    }
    static View load(Portal.Session s,Map<String,Object> pinned)throws Exception{
        if(s.expires()<=Portal.now() || !s.subject().equals(pinned.get(s.role().toLowerCase(Locale.ROOT))))
            throw new SecurityException();
        var proc=new ProcessBuilder("python3","-B","security-v19/records.py")
            .redirectError(ProcessBuilder.Redirect.INHERIT).start();
        try{
            try(var out=proc.getOutputStream()){
                out.write(JSONObjectUtils.toJSONString(Map.of("subject",s.subject(),"role",s.role())).getBytes(UTF_8));
            }
            if(!proc.waitFor(12,TimeUnit.SECONDS)||proc.exitValue()!=0||s.expires()<=Portal.now())
                throw new IOException("Ownership read failed");
            var data=JSONObjectUtils.parse(new String(proc.getInputStream().readAllBytes(),UTF_8));
            return render(data,s.role());
        }finally{if(proc.isAlive())proc.destroyForcibly();}
    }
    static View render(Map<String,Object> data,String role)throws IOException{
        if(!Boolean.TRUE.equals(data.get("linked")))throw new IOException();
        long total=((Number)data.get("count")).longValue();
        var rows=(List<?>)data.get("rows");
        if(total<0 || rows.size()!=Math.min(20L,total))throw new IOException();
        long weight=((Number)data.get("weight")).longValue(),crops=((Number)data.get("crops")).longValue();
        String heading=switch(role){case "Farmer"->"My listings";case "Consumer"->"Order history";default->"Sourcing requests";};
        String last=role.equals("Business")?"Deadline":"Status";
        var h=new StringBuilder("<div class=owned data-view=owned id=records><div class=bar><h2>"+heading+"</h2><a href=/auth/ aria-label='Refresh records'>↻ Refresh</a></div>");
        if(total==0)h.append("<div class=empty><b>No records yet</b><p>You can save a private draft while you plan.</p><a href=#drafts>Go to drafts →</a></div>");
        else {
            if(total>20)h.append("<p>Search and filters cover the latest 20 records.</p>");
            h.append("<div class=tools hidden><input type=search id=find aria-label='Search crop or ID' placeholder='Search crop or ID'><select id=filter aria-label='Filter by status'><option value=''>All statuses</option></select><button type=button id=sort>Newest ↓</button></div>");
            h.append("<div class=columns><span>Produce</span><span>Quantity</span><span>"+last+"</span></div><div id=rows>");
            for(Object row:rows){
                var r=(Map<?,?>)row;
                String state=escape(r.get("state"));
                String tone=switch(state){case "Delivered","Active"->"good";case "Cancelled","Hidden"->"bad";default->"other";};
                h.append("<div class=entry><div><b>").append(escape(r.get("crop"))).append("</b><small>#")
                 .append(escape(r.get("id"))).append("</small></div><span>").append(escape(r.get("kg")))
                 .append(" kg</span><em class=").append(tone).append(">").append(state).append("</em></div>");
            }
            h.append("</div><p role=status id=matches hidden></p>");
        }
        return new View(total,weight,crops,h.append("</div>").toString());
    }
}

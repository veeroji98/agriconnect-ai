import com.nimbusds.jose.util.JSONObjectUtils;
import com.sun.net.httpserver.HttpExchange;
import java.net.*;
import java.net.http.*;
import java.io.*;
import java.time.*;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import static java.nio.charset.StandardCharsets.UTF_8;

final class Market {
    static final List<String> CROPS=List.of("Vine tomatoes","Banganapalli mangoes","Foxtail millet",
        "Basmati rice","Green gram","Groundnuts","Red chillies","Fresh okra","Black grapes");
    static final Map<String,String> ACTION=Map.of("Farmer","Publish listing","Consumer","Reserve order","Business","Submit request");
    static final URI TARGET=URI.create("http://" + System.getenv("AGRI_GATEWAY") + "/api/market");
    record Pending(Map<String,Object> command,String summary,String from){
        Pending(Map<String,Object> command,String summary){this(command,summary,null);}
    }
    boolean reviewing(Portal.Session s){
        State state=states.computeIfAbsent(s,k->new State());
        synchronized(state){return state.pending!=null;}
    }
    static final class State {
        Pending pending;
        String notice="";
        boolean uncertain;
    }
    final Portal portal;
    final Map<Portal.Session,State> states=new ConcurrentHashMap<>();
    Market(Portal p){portal=p;}
    void cleanup(){states.keySet().removeIf(s->s.expires()<=Portal.now());}
    boolean authorized(Portal.Session s){
        return s!=null && ACTION.containsKey(s.role()) && s.expires()>Portal.now()
            && (portal.membership.linked(s)||s.subject().equals(portal.demoIds.get(s.role().toLowerCase(Locale.ROOT))));
    }
    static void require(boolean value){if(!value)throw new IllegalArgumentException();}
    static LocalDate today(){return LocalDate.now(ZoneId.of("Asia/Kolkata"));}
    static int number(String v,int max){
        require(v!=null && v.matches("[0-9]{1,6}"));
        int n=Integer.parseInt(v);
        require(n>0 && n<=max);
        return n;
    }
    static String lot(Map<?,?> l){
        return "#"+l.get("id")+" · "+CROPS.get(((Number)l.get("crop")).intValue())+" · "+l.get("place")
            +" · Grade "+l.get("grade")+" · ₹"+l.get("price")+"/kg";
    }
    HttpResponse<String> call(Portal.Session s,Map<String,Object> body)throws Exception{
        if(!authorized(s))throw new SecurityException();
        String key=portal.membership.key(s);
        var req=HttpRequest.newBuilder(TARGET).timeout(Duration.ofSeconds(10)).header("Authorization","Bearer "+key);
        if(body!=null)req.header("Content-Type","application/json").POST(HttpRequest.BodyPublishers.ofString(JSONObjectUtils.toJSONString(body)));
        return portal.api.http.send(req.build(),HttpResponse.BodyHandlers.ofString());
    }
    Map<String,Object> snapshot(Portal.Session s)throws Exception{
        var r=call(s,null);
        if(r.statusCode()!=200)throw new IOException();
        var data=JSONObjectUtils.parse(r.body());
        if(!s.role().equals(data.get("role")))throw new IOException();
        return data;
    }
    List<Map<?,?>> lots(Portal.Session s)throws Exception{
        var data=snapshot(s);
        List<Map<?,?>> out=new ArrayList<>();
        for(Object item:(List<?>)data.get("lots")){
            var l=(Map<?,?>)item;
            if(Boolean.TRUE.equals(l.get("active"))&&((Number)l.get("kg")).longValue()>0)out.add(l);
        }
        return out;
    }
    static Pending build(String role,Map<String,String> f,List<Map<?,?>> stock){
        int kg=number(f.get("kg"),100000);
        Map<String,Object> body=new LinkedHashMap<>();
        body.put("role",role);body.put("key","v143_"+Portal.random());body.put("kg",kg);
        String summary;
        if(role.equals("Consumer")){
            require(f.keySet().equals(Set.of("kg","lot")));
            Map<?,?> l=stock.stream().filter(v->v.get("id").toString().equals(f.get("lot"))).findFirst().orElseThrow(IllegalArgumentException::new);
            require(Boolean.TRUE.equals(l.get("active"))&&kg<=((Number)l.get("kg")).longValue());
            body.put("type","buy");body.put("id",l.get("id"));
            summary=lot(l)+" · "+kg+" kg · Total ₹"+(kg*((Number)l.get("price")).longValue())+". Reserves stock without payment.";
        }else{
            int crop=CROPS.indexOf(f.get("crop"));require(crop>=0);
            body.put("crop",crop);summary=CROPS.get(crop)+" · "+kg+" kg";
            if(role.equals("Farmer")){
                require(f.keySet().equals(Set.of("kg","crop","place","grade","price")));
                String place=f.get("place").strip(), grade=f.get("grade");
                require(place.matches("[A-Za-z][A-Za-z .-]{1,39}")&&Set.of("A","B").contains(grade));
                int price=number(f.get("price"),100000);
                body.put("type","list");body.put("price",price);body.put("grade",grade);body.put("place",place);
                summary+=" · Grade "+grade+" · "+place+" · ₹"+price+"/kg";
            }else{
                require(role.equals("Business")&&f.keySet().equals(Set.of("kg","crop","date")));
                String date=f.get("date");require(date.matches("[0-9]{4}-[0-9]{2}-[0-9]{2}")&&!LocalDate.parse(date).isBefore(today()));
                body.put("type","need");body.put("date",date);summary+=" · Due "+date;
            }
        }
        return new Pending(Collections.unmodifiableMap(body),summary);
    }
    static String input(String n,String v){return "<input type=hidden name="+n+" value=\""+v+"\">";}
    String render(Portal.Session s)throws Exception{
        if(!authorized(s))throw new SecurityException();
        State state=states.computeIfAbsent(s,k->new State());
        synchronized(state){
            String role=s.role(),action=ACTION.get(role);
            StringBuilder h=new StringBuilder("<div id=market><small>Marketplace · Local lab</small><h2>"+action+"</h2>");
            if(!state.notice.isEmpty())h.append("<p role=status class=notice>"+state.notice+"</p>");
            h.append("<form method=post action=/auth/market>"+input("csrf",s.csrf()));
            if(state.pending!=null){
                h.append(input("ticket",(String)state.pending.command().get("key"))+"<p class=review>"+Records.escape(state.pending.summary())+"</p>");
                h.append("<button class=primary name=step value=confirm>"+(state.uncertain?"Retry same request":"Confirm")+"</button>");
                if(!state.uncertain)h.append("<button name=step value=discard>Discard review</button>");
            }else{
                if(role.equals("Consumer")){
                    List<Map<?,?>> stock;
                    try{stock=lots(s);}catch(IOException e){return h+"</form><p>Listings unavailable. Refresh to retry.</p></div>";}
                    if(stock.isEmpty())return h+"</form><p>No stock available.</p></div>";
                    h.append("<label>Available lot<select name=lot required><option value=''>Choose a listing</option>");
                    for(var l:stock)h.append("<option value=\""+Records.escape(l.get("id"))+"\">"+Records.escape(lot(l)+" · "+l.get("kg")+" kg left")+"</option>");
                    h.append("</select></label>");
                }else h.append("<label>Produce<select name=crop>"+Portal.options(CROPS,"Foxtail millet")+"</select></label>");
                h.append("<label>Quantity in kg<input type=number min=1 max=100000 required name=kg></label>");
                if(role.equals("Farmer"))h.append("<label>Price per kg (₹)<input type=number required min=1 max=100000 name=price></label><label>Grade<select name=grade><option>A</option><option>B</option></select></label><label>Location<input name=place minlength=2 maxlength=40 required placeholder=Prakasam></label>");
                if(role.equals("Business"))h.append("<label>Deadline (India)<input type=date min="+today()+" required name=date></label>");
                h.append("<button name=step value=review class=primary>Review details →</button>");
            }
            return h+"</form></div>";
        }
    }
    void submit(HttpExchange x)throws Exception{
        String sid=Portal.cookie(x,"agri_sid");
        var s=portal.sessions.get(sid);
        if(!authorized(s)||!Portal.BASE.equals(x.getRequestHeaders().getFirst("Origin"))){ReadApi.reply(x,403,"{}");return;}
        byte[] raw=x.getRequestBody().readNBytes(2049);
        if(raw.length>2048){ReadApi.reply(x,413,"{}");return;}
        State st=states.computeIfAbsent(s,k->new State());
        synchronized(st){
            try{
                Map<String,String> f=new HashMap<>();
                for(String pair:new String(raw,UTF_8).split("&",-1)){
                    String[] kv=pair.split("=",2);
                    require(kv.length==2 && f.put(kv[0],URLDecoder.decode(kv[1],UTF_8))==null);
                }
                if(!s.csrf().equals(f.remove("csrf"))||portal.sessions.get(sid)!=s||!authorized(s)){ReadApi.reply(x,403,"{}");return;}
                String step=f.remove("step");
                if("order".equals(step)){
                    if(st.pending!=null){Portal.redirect(x,"/auth/#market");return;}
                    st.pending=Orders.review(s.role(),f,snapshot(s));
                    st.notice="Review this order action. Nothing has been submitted.";
                }else if("review".equals(step)){
                    require(st.pending==null);
                    st.pending=build(s.role(),f,s.role().equals("Consumer")?lots(s):List.of());
                    st.notice="Review before confirming. Nothing has been submitted.";
                }else{
                    if(st.pending==null||!f.keySet().equals(Set.of("ticket"))||!st.pending.command().get("key").equals(f.get("ticket"))){
                        ReadApi.reply(x,409,"{}");return;
                    }
                    if("discard".equals(step)&&!st.uncertain){
                        st.pending=null;st.notice="Review discarded.";
                    }else{
                        require("confirm".equals(step));
                        boolean retry=st.uncertain;
                        if(st.pending.from()!=null&&!retry&&!Orders.current(st.pending,snapshot(s))){
                            st.pending=null;st.notice="Order changed. Refresh orders and review again.";
                            Portal.redirect(x,"/auth/#market");return;
                        }
                        if(portal.sessions.get(sid)!=s||!authorized(s)){ReadApi.reply(x,403,"{}");return;}
                        st.uncertain=true;
                        st.notice="Outcome unknown. Check records before starting a new request. A retry uses the same request key.";
                        var result=call(s,st.pending.command());
                        if(result.statusCode()==200 && s.role().equals(JSONObjectUtils.parse(result.body()).get("role"))){
                            st.notice=st.pending.from()!=null?Orders.notice(st.pending,JSONObjectUtils.parse(result.body())):switch(s.role()){case "Farmer"->"Listing published.";case "Consumer"->"Stock reserved. No payment taken.";default->"Request submitted.";};
                            st.pending=null;st.uncertain=false;
                        }else if(!retry&&Set.of(400,403,409,422).contains(result.statusCode())){
                            st.pending=null;st.uncertain=false;st.notice="Request declined. Check details and current availability.";
                        }
                    }
                }
            }catch(IllegalArgumentException|DateTimeException e){
                if(!st.uncertain)st.notice="Check the fields and available stock. No new request was sent.";
            }catch(IOException|java.text.ParseException e){
                if(!st.uncertain)st.notice="Marketplace unavailable. Refresh and try again.";
            }
        }
        Portal.redirect(x,"/auth/#market");
    }
}

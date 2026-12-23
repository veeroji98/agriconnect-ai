import java.util.*;

final class Orders {
    static final Map<String,String> LABEL=Map.of("pay","Simulate payment","ship","Accept & dispatch",
        "receive","Confirm delivery","cancel","Cancel order");
    static final List<String> STEPS=List.of("Reserved","Paid","Dispatched","Delivered");
    static List<String> allowed(String role,Map<?,?> order){
        boolean seller=role.equals("Farmer");
        if(!seller&&(!Set.of("Consumer","Business").contains(role)||!role.equals(order.get("role"))))return List.of();
        String state=String.valueOf(order.get("status")),payment=String.valueOf(order.get("payment"));
        if(state.equals("Reserved")&&payment.equals("Pending"))
            return seller?List.of("cancel"):List.of("pay","cancel");
        if(state.equals("Paid")&&payment.equals("Held"))
            return seller?List.of("ship","cancel"):List.of("cancel");
        if(state.equals("Dispatched")&&payment.equals("Held")&&!seller)return List.of("receive");
        return List.of();
    }
    static Map<?,?> find(Map<String,Object> snapshot,String id){
        for(Object o:(List<?>)snapshot.get("orders")){
            Map<?,?> r=(Map<?,?>)o;
            if(id.equals(String.valueOf(r.get("id"))))return r;
        }
        throw new IllegalArgumentException();
    }
    static String description(Map<?,?> r){
        String crop=Market.CROPS.get(((Number)r.get("crop")).intValue());
        long amount=Math.multiplyExact(((Number)r.get("kg")).longValue(),((Number)r.get("price")).longValue());
        return "#"+r.get("id")+" · "+crop+" · "+r.get("kg")+" kg · ₹"+amount;
    }
    static String label(String action,Map<?,?> r){
        return action.equals("cancel")&&"Paid".equals(r.get("status"))?"Cancel & refund":LABEL.get(action);
    }
    static Market.Pending review(String role,Map<String,String> f,Map<String,Object> snapshot){
        Market.require(role.equals(snapshot.get("role"))&&f.keySet().equals(Set.of("id","action","from")));
        var r=find(snapshot,f.get("id"));
        String action=f.get("action");
        Market.require(f.get("from").equals(r.get("status"))&&allowed(role,r).contains(action));
        String effect=switch(action){
            case "pay"->"Hold the simulated amount. No real money moves.";
            case "ship"->"This marks the order as dispatched. Cancellation will close.";
            case "receive"->"Confirm receipt and settle the simulated payment.";
            default->r.get("status").equals("Paid")?"Restore stock and request a simulated refund.":"Release the reserved stock.";
        };
        var cmd=Map.<String,Object>of("type",action,"id",r.get("id"),"key","v143_"+Portal.random(),"role",role);
        return new Market.Pending(cmd,label(action,r)+" · "+description(r)+". "+effect,f.get("from"));
    }
    static boolean current(Market.Pending pending,Map<String,Object> snapshot){
        var c=pending.command();
        try{
            var row=find(snapshot,c.get("id").toString());
            return c.get("role").equals(snapshot.get("role"))&&pending.from().equals(row.get("status"))
                &&allowed((String)c.get("role"),row).contains(c.get("type"));
        }catch(IllegalArgumentException e){return false;}
    }
    static String notice(Market.Pending pending,Map<String,Object> snapshot){
        String id=String.valueOf(pending.command().get("id"));
        try{
            var r=find(snapshot,id);
            return "Order #"+Records.escape(id)+" · "+Records.escape(r.get("status"))+" · "+Records.escape(r.get("payment"))+
                (String.valueOf(r.get("payment")).startsWith("Processing")?". Refresh orders to check progress.":"");
        }catch(IllegalArgumentException e){return "Refresh orders to check the result.";}
    }
    static String render(Portal.Session s,Map<String,Object> snapshot,boolean locked){
        Market.require(s.role().equals(snapshot.get("role")));
        var rows=(List<?>)snapshot.get("orders");
        StringBuilder html=new StringBuilder("<section id=orders><div class=bar><h2>"+
            (s.role().equals("Farmer")?"Incoming orders":"Order tracking")+"</h2><a href='/auth/#orders'>↻ Refresh orders</a></div>"+
            "<p>Local payment simulator · No real money moves.</p>");
        if(rows.isEmpty())html.append("<p>No orders for this account yet.</p>");
        if(locked)html.append("<a href=#market>Finish the current review →</a>");
        for(Object item:rows){
            var r=(Map<?,?>)item;
            var actions=allowed(s.role(),r);
            String status=String.valueOf(r.get("status"));
            String payment=String.valueOf(r.get("payment"));
            boolean active=STEPS.contains(status)&&!status.equals("Delivered");
            html.append("<details class=order"+(active?" open":"")+"><summary>"+Records.escape(description(r))+
                "<span>"+Records.escape(status)+"</span></summary><div class=timeline>");
            if(r.get("events") instanceof List<?> events){
                for(Object e:events)if(e instanceof List<?> parts&&!parts.isEmpty())
                    html.append("<span>"+Records.escape(parts.getFirst())+"</span>");
            }
            html.append("</div><p>Payment · "+Records.escape(payment)+"</p>");
            if(payment.startsWith("Processing"))html.append("<p>Wait for the payment service and refresh before continuing.</p>");
            else if(active&&actions.isEmpty())html.append("<p>"+switch(status){
                case "Reserved"->"Waiting for buyer payment.";case "Paid"->"Waiting for dispatch.";default->"Waiting for the buyer to confirm delivery."; }+"</p>");
            if(!locked&&!actions.isEmpty()){
                html.append("<form method=post action=/auth/market>"+Market.input("step","order")+Market.input("csrf",s.csrf())+
                    Market.input("id",Long.toString(((Number)r.get("id")).longValue()))+Market.input("from",status));
                for(String a:actions)html.append("<button name=action value="+a+">"+Records.escape(label(a,r))+"</button>");
                html.append("</form>");
            }
            html.append("</details>");
        }
        return html.append("</section>").toString();
    }
}

import java.util.*;
public class OrdersTest {
 static Map<String,Object> row(String status,String payment){
  return Map.of("id",1,"crop",2,"role","Consumer","price",68,"kg",10,"status",status,"payment",payment);
 }
 static void check(boolean ok){if(!ok)throw new AssertionError();}
 public static void main(String[] args){
  var reserved=row("Reserved","Pending");var paid=row("Paid","Held");var dispatched=row("Dispatched","Held");
  check(Orders.allowed("Consumer",reserved).equals(List.of("pay","cancel")));
  check(Orders.allowed("Farmer",reserved).equals(List.of("cancel")));
  check(Orders.allowed("Consumer",paid).equals(List.of("cancel")));
  check(Orders.allowed("Farmer",paid).equals(List.of("ship","cancel")));
  check(Orders.allowed("Consumer",dispatched).equals(List.of("receive")));
  check(Orders.allowed("Farmer",dispatched).isEmpty());
  check(Orders.allowed("Business",reserved).isEmpty());
  for(String role:List.of("Consumer","Farmer","Business")){
   for(var r:List.of(row("Paid","Processing • automatic retry"),row("Delivered","Settled"),row("Cancelled","Refunded")))
    check(Orders.allowed(role,r).isEmpty());
  }
  var snap=Map.<String,Object>of("role","Consumer","orders",List.of(paid));
  var pending=Orders.review("Consumer",Map.of("from","Paid","id","1","action","cancel"),snap);
  check(pending.summary().contains("₹680")&&Orders.current(pending,snap));
  check(!Orders.current(pending,Map.of("role","Consumer","orders",List.of(dispatched))));
  check(!Orders.current(pending,Map.of("role","Consumer","orders",List.of())));
  try{Orders.review("Consumer",Map.of("from","Paid","id","1","action","ship"),snap);throw new AssertionError();}catch(IllegalArgumentException ok){}
  System.out.println("PASS V19 order transitions, role checks, pending payments and stale reviews. No orders changed.");
 }
}

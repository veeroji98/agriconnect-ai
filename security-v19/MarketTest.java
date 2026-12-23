import java.util.*;
public class MarketTest {
 static void check(boolean value){if(!value)throw new AssertionError();}
 static void rejected(Runnable task){
    try{task.run();throw new AssertionError();}
    catch(IllegalArgumentException expected){}
 }
 public static void main(String[] args){
    var listing=Map.of("crop","Foxtail millet","place","Prakasam","grade","A","price","68","kg","10");
    var l=Market.build("Farmer",listing,List.of());
    check(l.command().get("crop").equals(2)&&l.command().get("type").equals("list"));
    var need=Map.of("crop","Black grapes","date",Market.today().plusDays(1).toString(),"kg","10");
    check(Market.build("Business",need,List.of()).command().get("type").equals("need"));
    List<Map<?,?>> lots=List.of(Map.of("id",1,"kg",10,"price",68,"active",true,"crop",2,"grade","A","place","Prakasam"));
    var buy=Map.of("lot","1","kg","10");
    var b=Market.build("Consumer",buy,lots);
    check(b.summary().contains("₹680")&&b.command().get("type").equals("buy"));
    check(!b.command().get("key").equals(Market.build("Consumer",buy,lots).command().get("key")));
    rejected(()->Market.build("Business",listing,lots));
    rejected(()->Market.build("Personal",need,lots));
    rejected(()->Market.build("Consumer",Map.of("lot","1","kg","11"),lots));
    rejected(()->Market.build("Consumer",Map.of("lot","1","kg","1","role","Farmer"),lots));
    rejected(()->Market.build("Consumer",buy,List.of()));
    rejected(()->Market.build("Business",Map.of("crop","Black grapes","date","2020-01-01","kg","10"),lots));
    System.out.println("PASS V19 marketplace command checks. No gateway writes.");
 }
}

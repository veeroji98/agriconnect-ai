import java.util.*;
final class MembershipTest {
 static void check(boolean ok){if(!ok)throw new AssertionError();}
 public static void main(String[] args)throws Exception{
  var fields=Map.of("step","create","name","My Farm","role","Farmer","place","Guntur","consent","yes");
  var a=Membership.newLink(UUID.randomUUID().toString(),fields);
  var b=Membership.newLink(UUID.randomUUID().toString(),fields);
  check(!a.get("email").equals(b.get("email"))&&!a.get("password").equals(b.get("password")));
  var bad=new HashMap<>(fields);
  bad.put("role","Worker");
  try{Membership.newLink("test",bad);throw new AssertionError();}catch(IllegalArgumentException ok){}
  var rows=List.of(Map.of("id",1,"mine",true,"crop",2,"kg",10,"date","2030-01-01"),Map.of("id",2,"mine",false,"crop",2,"kg",42));
  var result=Membership.view("Business",Map.of("role","Business","needs",rows));
  check(result.total()==1&&result.weight()==10);
  try{Membership.view("Farmer",Map.of("role","Farmer","verification","demo"));throw new AssertionError();}catch(java.io.IOException ok){}
  System.out.println("PASS V19 isolated credentials, role restrictions and personal procurement filtering. No accounts created.");
 }
}

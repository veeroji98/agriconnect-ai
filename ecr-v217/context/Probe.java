import java.net.*;
public class Probe {
 public static void main(String[] args)throws Exception{
  var c=(HttpURLConnection)URI.create("http://127.0.0.1:"+args[0]).toURL().openConnection();
  c.setConnectTimeout(2000);c.setReadTimeout(3000);
  if(c.getResponseCode()!=200)System.exit(1);
 }
}

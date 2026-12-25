    // The existing demo role binding is the only mapping to a marketplace actor.
    private final java.util.concurrent.Semaphore exchangeSlot=new java.util.concurrent.Semaphore(1);
    private void exchange341(HttpExchange x,Portal.Session s)throws Exception{
        var h=x.getRequestHeaders();
        int actor=switch(s.role()){case "Farmer" -> 1; case "Consumer" -> 2; case "Business" -> 3; default -> 0;};
        if(actor==0 || !s.subject().equals(portal.demoIds.get(s.role().toLowerCase(java.util.Locale.ROOT))) ||
           !Portal.BASE.equals("https://app.agriconnectai.com") ||
           !Portal.BASE.equals(h.getFirst("Origin")) || !s.csrf().equals(h.getFirst("X-Agri-CSRF"))){
            ReadApi.reply(x,403,"{}");return;
        }
        if(!"application/json".equals(h.getFirst("Content-Type"))){ReadApi.reply(x,415,"{}");return;}
        byte[] input=x.getRequestBody().readNBytes(4097);
        if(input.length>4096){ReadApi.reply(x,413,"{}");return;}
        if(!exchangeSlot.tryAcquire(2,java.util.concurrent.TimeUnit.SECONDS)){ReadApi.reply(x,503,"{}");return;}
        try{
            if(portal.sessions.get(Portal.cookie(x,"__Host-agri_sid"))!=s||s.expires()<=Portal.now()){ReadApi.reply(x,401,"{}");return;}
            String worker="import gzip,base64;exec(gzip.decompress(base64.b64decode('WORKER341')))";
            var builder=new ProcessBuilder("/usr/bin/python3","-I","-B","-c",worker,String.valueOf(actor));
            builder.environment().clear();
            builder.redirectError(ProcessBuilder.Redirect.DISCARD);
            var child=builder.start();
            try{
                try(var out=child.getOutputStream()){out.write(input);}
                byte[] data=child.getInputStream().readNBytes(4000001);
                if(data.length>4000000||!child.waitFor(2,java.util.concurrent.TimeUnit.SECONDS)){
                    ReadApi.reply(x,503,"{}");return;
                }
                if(portal.sessions.get(Portal.cookie(x,"__Host-agri_sid"))!=s||s.expires()<=Portal.now()){ReadApi.reply(x,401,"{}");return;}
                int status=switch(child.exitValue()){case 0->200;case 4->400;default->503;};
                ReadApi.reply(x,status,status==503?"{}":new String(data,UTF_8));
            }finally{child.destroyForcibly();}
        }finally{exchangeSlot.release();}
    }


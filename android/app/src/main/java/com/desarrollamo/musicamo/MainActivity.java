package com.desarrollamo.musicamo;

import android.app.*;
import android.os.*;
import android.content.*;
import android.database.Cursor;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.media.*;
import android.net.Uri;
import android.provider.MediaStore;
import android.view.*;
import android.widget.*;
import android.text.SpannableString;
import android.text.style.ForegroundColorSpan;
import com.yausername.youtubedl_android.YoutubeDL;
import com.yausername.youtubedl_android.YoutubeDLRequest;
import com.yausername.ffmpeg.FFmpeg;
import kotlin.Unit;
import org.json.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.regex.*;

public class MainActivity extends Activity {
    final int BG=0xff101927, PANEL=0xff19283b, INK=0xffedf4ff, CYAN=0xff83d7f4, PINK=0xfff36cb6, GREEN=0xff36d9a2, RED=0xffef535c;
    final ExecutorService worker=Executors.newSingleThreadExecutor();
    final Handler handler=new Handler(Looper.getMainLooper());
    final LinkedHashMap<String,String> links=new LinkedHashMap<>();
    final LinkedHashMap<String,Track> library=new LinkedHashMap<>();
    final ArrayList<String> history=new ArrayList<>();
    final LinkedHashMap<String,LinkedHashSet<String>> playlists=new LinkedHashMap<>();
    static final Pattern URL=Pattern.compile("https?://[^\\s<>\\\"{}]+");
    static final Pattern VIDEO=Pattern.compile("[A-Za-z0-9_-]{11}");
    LinearLayout main,body,queueRows,libraryRows,historyRows;
    TextView status,now,timer;
    EditText input; Spinner quality,filter; ProgressBar progress;
    Button start,update,cancel,play;
    ImageView art; SeekBar seek; MediaPlayer player;
    Track current; volatile boolean busy=false,stopping=false,ready=false; volatile String processId=null;
    int tab=0; boolean dragging=false;
    static class Track {
        String id,title,uri;
        Track(String id,String title,String uri){this.id=id;this.title=title;this.uri=uri;}
    }
    static String normalize(String raw) {
        try {
            Uri u=Uri.parse(raw.trim()); String h=u.getHost(),id=null;
            if(!"https".equals(u.getScheme())&&!"http".equals(u.getScheme()))return null;
            if(h==null||u.getUserInfo()!=null)return null;
            if(h.equals("youtu.be")||h.equals("www.youtu.be"))id=u.getLastPathSegment();
            else if(Arrays.asList("youtube.com","www.youtube.com","m.youtube.com","music.youtube.com").contains(h)){
                if("/watch".equals(u.getPath()))id=u.getQueryParameter("v");
                else if(u.getPath()!=null&&(u.getPath().startsWith("/shorts/")||u.getPath().startsWith("/live/")))id=u.getLastPathSegment();
            }
            return id!=null&&VIDEO.matcher(id).matches()?id:null;
        }catch(Exception e){return null;}
    }
    @Override public void onCreate(Bundle b) {
        super.onCreate(b); getWindow().setStatusBarColor(BG); getWindow().setNavigationBarColor(BG);
        load(); build(); incoming(getIntent()); render();
        worker.execute(()->{try{initTools(); showStatus("Motor listo · yt-dlp "+YoutubeDL.INSTANCE.versionName(this));}catch(Exception e){showStatus("Motor: "+message(e));}});
        handler.post(tick);
    }
    @Override protected void onNewIntent(Intent i){super.onNewIntent(i);setIntent(i);incoming(i);}
    void incoming(Intent i){if(i!=null&&Intent.ACTION_SEND.equals(i.getAction())){String s=i.getStringExtra(Intent.EXTRA_TEXT);if(s!=null)addText(s);i.setAction(null);}}
    int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    LinearLayout column(){LinearLayout v=new LinearLayout(this);v.setOrientation(1);return v;}
    LinearLayout row(){LinearLayout v=new LinearLayout(this);v.setOrientation(0);v.setGravity(Gravity.CENTER_VERTICAL);return v;}
    GradientDrawable background(int color,int radius){GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(radius));return d;}
    TextView text(String s,int size,int color){TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(color);return t;}
    Button button(String label,Runnable action){Button b=new Button(this);b.setText(label);b.setAllCaps(false);b.setTextColor(INK);b.setTextSize(13);b.setBackgroundTintList(android.content.res.ColorStateList.valueOf(PANEL));b.setOnClickListener(v->action.run());return b;}
    void equal(LinearLayout r,View v){r.addView(v,new LinearLayout.LayoutParams(0,-2,1));}
    void build(){
        main=column(); main.setBackgroundColor(BG);
        main.setPadding(dp(14),dp(12),dp(14),dp(10));
        if(Build.VERSION.SDK_INT>=35)main.setOnApplyWindowInsetsListener((v,in)->{android.graphics.Insets x=in.getInsets(WindowInsets.Type.systemBars());v.setPadding(dp(14)+x.left,dp(12)+x.top,dp(14)+x.right,dp(10)+x.bottom);return in;});
        setContentView(main);
        LinearLayout head=row();ImageView logo=new ImageView(this);logo.setImageResource(com.desarrollamo.musicamo.R.drawable.musicamo);head.addView(logo,new LinearLayout.LayoutParams(dp(58),dp(58)));
        LinearLayout brand=column();brand.setPadding(dp(8),0,0,0);
        TextView title=text("MusicAMO",30,RED);SpannableString n=new SpannableString("MusicAMO");n.setSpan(new ForegroundColorSpan(PINK),5,8,0);title.setText(n);title.setTypeface(null,Typeface.BOLD);brand.addView(title);
        TextView sub=text("DesarrollAMO · Android 0.1",12,CYAN);SpannableString q=new SpannableString("DesarrollAMO · Android 0.1");q.setSpan(new ForegroundColorSpan(PINK),9,12,0);sub.setText(q);brand.addView(sub);head.addView(brand);main.addView(head);
        status=text("Comprobando herramientas...",12,CYAN);main.addView(status);
        LinearLayout nav=row();equal(nav,button("Descargas",()->switchTab(0)));equal(nav,button("Biblioteca",()->switchTab(1)));equal(nav,button("Historial",()->switchTab(2)));main.addView(nav);
        ScrollView scroll=new ScrollView(this);body=column();scroll.addView(body);main.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        LinearLayout playerBox=row();playerBox.setBackground(background(PANEL,14));playerBox.setPadding(dp(9),dp(8),dp(9),dp(8));
        art=new ImageView(this);art.setScaleType(ImageView.ScaleType.CENTER_CROP);art.setImageResource(R.drawable.musicamo);playerBox.addView(art,new LinearLayout.LayoutParams(dp(66),dp(66)));
        LinearLayout pc=column();pc.setPadding(dp(8),0,0,0);now=text("Reproductor local",14,INK);now.setMaxLines(2);pc.addView(now);
        seek=new SeekBar(this);seek.setMax(1000);pc.addView(seek);
        seek.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){public void onProgressChanged(SeekBar s,int p,boolean u){}public void onStartTrackingTouch(SeekBar s){dragging=true;}public void onStopTrackingTouch(SeekBar s){dragging=false;if(player!=null)try{player.seekTo((int)((long)player.getDuration()*s.getProgress()/1000));}catch(Exception ignored){}}});
        LinearLayout controls=row();play=button("▶",()->toggle());controls.addView(play);controls.addView(button("■",()->stopPlayer()));timer=text("0:00 / 0:00",11,CYAN);controls.addView(timer);pc.addView(controls);playerBox.addView(pc,new LinearLayout.LayoutParams(0,-2,1));main.addView(playerBox);
        switchTab(0);
    }
    void switchTab(int t){
        tab=t;body.removeAllViews();
        if(t==0){
            body.addView(text("Compartí desde YouTube → MusicAMO o pegá enlaces autorizados.",13,INK));
            input=new EditText(this);input.setHint("Enlaces, uno por línea");input.setTextColor(INK);input.setHintTextColor(0xffa8bad0);input.setMinLines(2);input.setMaxLines(4);body.addView(input);
            LinearLayout a=row();equal(a,button("+ Agregar",()->{addText(input.getText().toString());input.setText("");}));equal(a,button("Importar TXT",()->openDocument("text/plain",10)));body.addView(a);
            quality=new Spinner(this);quality.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"128 kbps","192 kbps","256 kbps","320 kbps"}));quality.setSelection(getPreferences(0).getInt("quality",1));body.addView(quality);
            start=button("Descargar MP3",()->download());start.setTextColor(GREEN);cancel=button("Cancelar",()->cancelDownload());update=button("Actualizar motor",()->updateTools());LinearLayout r=row();equal(r,start);equal(r,cancel);equal(r,update);body.addView(r);
            progress=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);progress.setMax(100);body.addView(progress);queueRows=column();body.addView(queueRows);
        }else if(t==1){
            filter=new Spinner(this);ArrayList<String> names=new ArrayList<>();names.add("Todas");names.addAll(playlists.keySet());filter.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,names));body.addView(filter);
            filter.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){public void onItemSelected(AdapterView<?> p,View v,int pos,long id){render();}public void onNothingSelected(AdapterView<?> p){}});
            LinearLayout r=row();equal(r,button("Importar MP3",()->openDocument("audio/*",11)));equal(r,button("Exportar lista",()->openTree()));body.addView(r);libraryRows=column();body.addView(libraryRows);
        }else{historyRows=column();body.addView(historyRows);}
        render();
    }
    void addText(String s){
        Matcher m=URL.matcher(s);int added=0;while(m.find()){String id=normalize(m.group());if(id!=null&&!links.containsKey(id)&&!available(library.get(id))){links.put(id,"Pendiente");added++;}}
        save();render();Toast.makeText(this,added==0?"Ya en MusicAMO o enlace no válido":added+" enlace(s) agregado(s)",Toast.LENGTH_SHORT).show();
    }
    boolean available(Track t){if(t==null)return false;try(android.os.ParcelFileDescriptor fd=getContentResolver().openFileDescriptor(Uri.parse(t.uri),"r")){return fd!=null&&fd.getStatSize()!=0;}catch(Exception e){return false;}}
    void render(){
        if(tab==0&&queueRows!=null){queueRows.removeAllViews();for(String id:links.keySet()){
            LinearLayout r=row();TextView label=text(id+" · "+(available(library.get(id))?"✓ Descargado":links.get(id)),13,available(library.get(id))?GREEN:INK);r.addView(label,new LinearLayout.LayoutParams(0,-2,1));
            Button remove=button("Quitar",()->{if(!busy){links.remove(id);save();render();}});remove.setEnabled(!busy);r.addView(remove);queueRows.addView(r);}
            start.setEnabled(!busy);update.setEnabled(!busy);cancel.setEnabled(busy);
        }else if(tab==1&&libraryRows!=null){
            libraryRows.removeAllViews();String f=filter.getSelectedItem()==null?"Todas":filter.getSelectedItem().toString();
            for(Track t:library.values()){if(!available(t)||(!f.equals("Todas")&&!playlists.getOrDefault(f,new LinkedHashSet<>()).contains(t.id)))continue;
                LinearLayout r=row();TextView name=text(t.title,14,INK);name.setMaxLines(2);r.addView(name,new LinearLayout.LayoutParams(0,-2,1));r.addView(button("▶",()->playTrack(t)));r.addView(button("♡",()->{playlists.computeIfAbsent("Favoritos",x->new LinkedHashSet<>()).add(t.id);save();Toast.makeText(this,"Favorito guardado",0).show();}));r.addView(button("+",()->playlist(t)));libraryRows.addView(r);}
        }else if(tab==2&&historyRows!=null){historyRows.removeAllViews();for(int i=history.size()-1;i>=0;i--)historyRows.addView(text(history.get(i),13,INK));}
    }
    void playlist(Track t){EditText e=new EditText(this);e.setHint("Nombre");new AlertDialog.Builder(this).setTitle("Agregar a playlist").setView(e).setPositiveButton("Guardar",(d,w)->{String name=e.getText().toString().trim();if(!name.isEmpty()&&!name.equals("Todas")){playlists.computeIfAbsent(name,x->new LinkedHashSet<>()).add(t.id);save();switchTab(1);}}).setNegativeButton("Cancelar",null).show();}
    void initTools()throws Exception{if(!ready){YoutubeDL.INSTANCE.init(getApplicationContext());FFmpeg.INSTANCE.init(getApplicationContext());ready=true;}}
    String message(Throwable e){return e.getMessage()==null?e.getClass().getSimpleName():e.getMessage();}
    void showStatus(String s){runOnUiThread(()->status.setText(s));}
    void updateTools(){
        if(busy)return;busy=true;render();worker.execute(()->{try{initTools();showStatus("Actualizando yt-dlp...");YoutubeDL.INSTANCE.updateYoutubeDL(this,YoutubeDL.UpdateChannel._STABLE);showStatus("yt-dlp "+YoutubeDL.INSTANCE.versionName(this));}catch(Exception e){showStatus("Actualización: "+message(e));}finally{busy=false;runOnUiThread(this::render);}});
    }
    void download(){
        if(busy)return;String pending=input.getText().toString();if(!pending.trim().isEmpty()){addText(pending);input.setText("");}
        ArrayList<String> todo=new ArrayList<>();for(String id:links.keySet())if(!available(library.get(id)))todo.add(id);
        if(todo.isEmpty()){showStatus("No hay temas nuevos.");return;}
        int selected=quality.getSelectedItemPosition();getPreferences(0).edit().putInt("quality",selected).apply();String rate=new String[]{"128K","192K","256K","320K"}[selected];
        new AlertDialog.Builder(this).setTitle("Descargar audio autorizado").setMessage("Confirmá que tenés permiso para descargar estos "+todo.size()+" enlaces.").setNegativeButton("Cancelar",null).setPositiveButton("Descargar",(d,w)->runDownloads(todo,rate)).show();
    }
    void runDownloads(ArrayList<String> todo,String rate){
        busy=true;stopping=false;render();worker.execute(()->{
            try{initTools();for(String id:todo){if(stopping)break;processId="musicamo-"+id;File staging=new File(getCacheDir(),"audio-"+id);staging.mkdirs();
                runOnUiThread(()->{links.put(id,"Descargando");render();});
                try{
                    YoutubeDLRequest req=new YoutubeDLRequest("https://www.youtube.com/watch?v="+id);
                    req.addOption("--ignore-config");req.addOption("--no-playlist");req.addOption("--no-mtime");req.addOption("--no-overwrites");req.addOption("-x");req.addOption("--audio-format","mp3");req.addOption("--audio-quality",rate);req.addOption("--embed-metadata");req.addOption("--embed-thumbnail");req.addOption("--convert-thumbnails","jpg");req.addOption("-o",new File(staging,"%(title).100s [%(id)s].%(ext)s").getAbsolutePath());
                    YoutubeDL.INSTANCE.execute(req,processId,(pct,eta,line)->{runOnUiThread(()->{if(tab==0&&progress!=null)progress.setProgress(Math.max(0,Math.min(100,pct.intValue())));status.setText(id+" · "+Math.max(0,pct.intValue())+"%");});return Unit.INSTANCE;});
                    File[] songs=staging.listFiles(f->f.isFile()&&f.getName().endsWith(".mp3")&&f.length()>0);
                    if(stopping)throw new InterruptedException("Cancelado");
                    if(songs==null||songs.length!=1)throw new IOException("No se generó un MP3");
                    Track track=publish(id,songs[0].getName(),new FileInputStream(songs[0]));runOnUiThread(()->{library.put(id,track);links.put(id,"Finalizado");record(id,"Finalizado");render();});
                    File[] all=staging.listFiles();if(all!=null)for(File x:all)x.delete();staging.delete();
                }catch(Exception e){String error=stopping?"Cancelado":message(e);runOnUiThread(()->{links.put(id,"Error: "+error);record(id,"Error: "+error);render();});}
                finally{processId=null;}
            }}catch(Exception e){showStatus("Motor: "+message(e));}finally{busy=false;runOnUiThread(()->{save();render();status.setText(stopping?"Cancelado":"Cola finalizada. Revisá el historial.");});}
        });
    }
    void cancelDownload(){stopping=true;String p=processId;if(p!=null)new Thread(()->YoutubeDL.INSTANCE.destroyProcessById(p)).start();}
    Track publish(String id,String filename,InputStream in)throws IOException{
        ContentValues v=new ContentValues();v.put(MediaStore.Audio.Media.DISPLAY_NAME,filename);v.put(MediaStore.Audio.Media.MIME_TYPE,"audio/mpeg");v.put(MediaStore.Audio.Media.RELATIVE_PATH,"Music/MusicAMO");v.put(MediaStore.Audio.Media.IS_PENDING,1);
        Uri uri=getContentResolver().insert(MediaStore.Audio.Media.EXTERNAL_CONTENT_URI,v);if(uri==null){in.close();throw new IOException("Almacenamiento no disponible");}
        try(InputStream src=in;OutputStream out=getContentResolver().openOutputStream(uri)){if(out==null)throw new IOException("Sin acceso al archivo");copy(src,out);}
        catch(Exception e){getContentResolver().delete(uri,null,null);throw new IOException(e);}
        v.clear();v.put(MediaStore.Audio.Media.IS_PENDING,0);getContentResolver().update(uri,v,null,null);return new Track(id,filename.replaceFirst("(?i)\\.mp3$",""),uri.toString());
    }
    static void copy(InputStream in,OutputStream out)throws IOException{byte[] b=new byte[65536];for(int n;(n=in.read(b))!=-1;)out.write(b,0,n);}
    void openDocument(String mime,int request){Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.setType(mime);i.addCategory(Intent.CATEGORY_OPENABLE);startActivityForResult(i,request);}
    void openTree(){startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE),12);}
    @Override protected void onActivityResult(int req,int result,Intent data){super.onActivityResult(req,result,data);if(result!=RESULT_OK||data==null||data.getData()==null)return;Uri uri=data.getData();
        if(req==10){try(InputStream in=getContentResolver().openInputStream(uri)){ByteArrayOutputStream out=new ByteArrayOutputStream();copy(in,out);addText(out.toString("UTF-8"));}catch(Exception e){showStatus(message(e));}}
        if(req==11){String name="Audio.mp3";try(Cursor c=getContentResolver().query(uri,new String[]{"_display_name"},null,null,null)){if(c!=null&&c.moveToFirst())name=c.getString(0);}catch(Exception ignored){}
            if(!name.toLowerCase(Locale.ROOT).endsWith(".mp3")){showStatus("Seleccioná un MP3.");return;}
            final String filename=name;worker.execute(()->{try{String id="local-"+UUID.randomUUID();Track t=publish(id,filename,getContentResolver().openInputStream(uri));runOnUiThread(()->{library.put(id,t);record(id,"Importado");render();});}catch(Exception e){showStatus(message(e));}});
        }
        if(req==12){ArrayList<Track> selected=new ArrayList<>();String f=filter==null||filter.getSelectedItem()==null?"Todas":filter.getSelectedItem().toString();for(Track t:library.values())if(available(t)&&(f.equals("Todas")||playlists.getOrDefault(f,new LinkedHashSet<>()).contains(t.id)))selected.add(t);
            worker.execute(()->{int count=0;try{Uri parent=android.provider.DocumentsContract.buildDocumentUriUsingTree(uri,android.provider.DocumentsContract.getTreeDocumentId(uri));for(Track t:selected){Uri file=android.provider.DocumentsContract.createDocument(getContentResolver(),parent,"audio/mpeg",t.title+".mp3");if(file==null)continue;try(InputStream in=getContentResolver().openInputStream(Uri.parse(t.uri));OutputStream out=getContentResolver().openOutputStream(file)){copy(in,out);count++;}}showStatus("Exportados "+count+" MP3");}catch(Exception e){showStatus("Exportación: "+message(e));}});
        }
    }
    void playTrack(Track t){try{stopPlayer();current=t;player=new MediaPlayer();player.setDataSource(this,Uri.parse(t.uri));player.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build());player.prepare();player.start();now.setText(t.title);play.setText("Ⅱ");try(MediaMetadataRetriever m=new MediaMetadataRetriever()){m.setDataSource(this,Uri.parse(t.uri));byte[] b=m.getEmbeddedPicture();if(b!=null)art.setImageBitmap(BitmapFactory.decodeByteArray(b,0,b.length));}catch(Exception ignored){}player.setOnCompletionListener(x->stopPlayer());}catch(Exception e){stopPlayer();showStatus("Audio: "+message(e));}}
    void toggle(){if(player==null){if(current!=null)playTrack(current);return;}try{if(player.isPlaying()){player.pause();play.setText("▶");}else{player.start();play.setText("Ⅱ");}}catch(Exception e){stopPlayer();}}
    void stopPlayer(){if(player!=null){player.release();player=null;}if(play!=null){play.setText("▶");seek.setProgress(0);timer.setText("0:00 / 0:00");art.setImageResource(R.drawable.musicamo);}}
    String fmt(int ms){return String.format(Locale.ROOT,"%d:%02d",ms/60000,(ms/1000)%60);}
    final Runnable tick=new Runnable(){public void run(){if(player!=null)try{int p=player.getCurrentPosition(),d=player.getDuration();if(!dragging&&d>0)seek.setProgress((int)((long)p*1000/d));timer.setText(fmt(p)+" / "+fmt(d));}catch(Exception ignored){}handler.postDelayed(this,300);}};
    void record(String id,String s){history.add(new java.text.SimpleDateFormat("yyyy-MM-dd HH:mm",Locale.ROOT).format(new Date())+" · "+id+" · "+s);while(history.size()>300)history.remove(0);save();}
    void save(){try{JSONObject j=new JSONObject();JSONObject q=new JSONObject(links);JSONArray a=new JSONArray();for(Track t:library.values())a.put(new JSONObject().put("id",t.id).put("title",t.title).put("uri",t.uri));JSONObject p=new JSONObject();for(String n:playlists.keySet())p.put(n,new JSONArray(playlists.get(n)));j.put("queue",q).put("library",a).put("history",new JSONArray(history)).put("playlists",p);getPreferences(0).edit().putString("data",j.toString()).apply();}catch(Exception e){showStatus("No se guardó: "+message(e));}}
    void load(){try{JSONObject j=new JSONObject(getPreferences(0).getString("data","{}"));JSONObject q=j.optJSONObject("queue");if(q!=null)for(Iterator<String> it=q.keys();it.hasNext();){String k=it.next();links.put(k,q.getString(k));}JSONArray a=j.optJSONArray("library");if(a!=null)for(int i=0;i<a.length();i++){JSONObject t=a.getJSONObject(i);library.put(t.getString("id"),new Track(t.getString("id"),t.getString("title"),t.getString("uri")));}JSONArray h=j.optJSONArray("history");if(h!=null)for(int i=0;i<h.length();i++)history.add(h.getString(i));JSONObject p=j.optJSONObject("playlists");if(p!=null)for(Iterator<String> it=p.keys();it.hasNext();){String n=it.next();JSONArray v=p.getJSONArray(n);LinkedHashSet<String> set=new LinkedHashSet<>();for(int i=0;i<v.length();i++)set.add(v.getString(i));playlists.put(n,set);}}catch(Exception ignored){}playlists.putIfAbsent("Favoritos",new LinkedHashSet<>());}
    @Override protected void onDestroy(){handler.removeCallbacks(tick);cancelDownload();stopPlayer();worker.shutdown();super.onDestroy();}
}

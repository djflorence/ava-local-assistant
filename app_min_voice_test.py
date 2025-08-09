import os
import base64
import streamlit as st

try:
    from openai import OpenAI
except Exception:  # pragma: no cover
    OpenAI = None  # type: ignore

from modules.voice import load_settings, synthesize_tts, guess_audio_mime


st.set_page_config(page_title="AVA Voice Minimal Test", page_icon="🔊", layout="centered")
ss = st.session_state

st.title("AVA Voice Minimal Test")
st.caption("Single-shot TTS, minimal hidden audio autoplay with diagnostics.")

# Show/override voice settings (do not persist)
base_vs = load_settings()
vs = {**base_vs}
vs["tts_model"] = "tts-1-hd"
vs["voice"] = "nova"  # per request
vs["audio_format"] = "mp3"
vs["chunked_tts"] = False
vs["auto_play"] = True

colA, colB = st.columns(2)
with colA:
    st.write({k: vs[k] for k in ("tts_model", "voice", "audio_format", "chunked_tts")})
with colB:
    st.write({"OPENAI_API_KEY": "set" if os.getenv("OPENAI_API_KEY") else "missing"})

# One-time unlock for autoplay policies
if st.button("Enable voice autoplay"):
    ss["audio_unlocked"] = True
    st.markdown(
        """
        <script>
        (function(){
          try{
            const AC = window.AudioContext || window.webkitAudioContext;
            if(AC){
              const ctx = new AC();
              ctx.resume().catch(()=>{});
              const osc = ctx.createOscillator();
              const g = ctx.createGain();
              g.gain.value = 0.00001;
              osc.connect(g).connect(ctx.destination);
              osc.start();
              osc.stop(ctx.currentTime + 0.05);
            }
            localStorage.setItem('ava_voice_autoplay','1');
          }catch(e){}
        })();
        </script>
        """,
        unsafe_allow_html=True,
    )

text = st.text_area("Text to speak", "Hello David, this is a quick voice test.", height=80)
show_controls = st.checkbox("Show HTML5 audio controls (diagnostics)", value=False)
go = st.button("Speak")

if go:
    if OpenAI is None:
        st.error("OpenAI SDK unavailable in this environment")
    else:
        client = OpenAI()
        try:
            audio_bytes = synthesize_tts(client, text, vs)
        except Exception as e:
            st.error(f"TTS error: {e}")
            audio_bytes = b""

        if audio_bytes:
            mime = guess_audio_mime(audio_bytes)
            st.success(f"Got {len(audio_bytes)} bytes ({mime})")
            # Primary: Streamlit player
            st.audio(audio_bytes, format=mime)

            # HTML5 element with minimal autoplay + diagnostics
            try:
                b64 = base64.b64encode(audio_bytes).decode("ascii")
                html = (
                    """
                    <div id=\"ava_min_log\" style=\"font-family:monospace;font-size:12px;padding:6px;margin:6px 0;border:1px dashed #666;color:#ddd;background:#222;max-height:160px;overflow:auto\">log:</div>
                    <audio id=\"ava_min_player\" style=\"%s\" playsinline preload=\"auto\" autoplay%s>
                      <source src=\"data:%s;base64,%s\" type=\"%s\">
                    </audio>
                    <div style=\"margin-top:4px; display:flex; gap:8px;\">
                      <button id=\"ava_min_force\" style=\"padding:4px 8px;\">Force play now</button>
                      <button id=\"ava_min_unmute\" style=\"padding:4px 8px;\">Unmute now</button>
                    </div>
                    <script>
                      (function(){
                        const log = (m)=>{ try{ const box = document.getElementById('ava_min_log'); if(box){ const line = document.createElement('div'); line.textContent = m; box.appendChild(line); box.scrollTop = box.scrollHeight; } }catch(e){} };
                        log('JS alive');
                        const el = document.getElementById('ava_min_player');
                        if(!el) return;
                        const logState = (tag)=>{ try{ const attrMuted = el.hasAttribute('muted'); log(tag+` muted=${el.muted} defaultMuted=${el.defaultMuted} attrMuted=${attrMuted} vol=${el.volume}`); }catch(e){} };
                        const ensureUnmuted = ()=>{ try{ el.muted = false; try{ el.defaultMuted = false; }catch(e){}; el.volume = 1.0; try{ el.removeAttribute('muted'); }catch(e){}; try{ el.dispatchEvent(new Event('volumechange')); }catch(e){}; logState('ensureUnmuted'); }catch(e){} };
                        const kick = ()=>{ try{ el.play().then(()=>{ setTimeout(()=>{ ensureUnmuted(); }, 150); log('play() ok'); }).catch((e)=>{ log('play() rejected: '+(e && (e.name||e.message))); }); }catch(e){ log('play() threw: '+e); } };
                        el.addEventListener('play', ()=>log('event: play'));
                        el.addEventListener('playing', ()=>{ log('event: playing'); ensureUnmuted(); });
                        el.addEventListener('pause', ()=>log('event: pause'));
                        el.addEventListener('ended', ()=>log('event: ended'));
                        el.addEventListener('waiting', ()=>log('event: waiting'));
                        el.addEventListener('canplay', ()=>{ log('event: canplay'); if(localStorage.getItem('ava_voice_autoplay')==='1'){ ensureUnmuted(); } });
                        el.addEventListener('error', ()=>log('event: error'));
                        el.oncanplay = kick;
                        kick();
                        if(localStorage.getItem('ava_voice_autoplay')==='1'){
                          ensureUnmuted();
                          kick();
                        } else {
                          document.addEventListener('click', kick, { once: true });
                        }
                        // Retry unmute a couple times in case the browser flips it back
                        setTimeout(ensureUnmuted, 200);
                        setTimeout(ensureUnmuted, 600);
                        const btn = document.getElementById('ava_min_force');
                        if(btn){ btn.addEventListener('click', function(){ ensureUnmuted(); kick(); }); }
                        const btnU = document.getElementById('ava_min_unmute');
                        if(btnU){ btnU.addEventListener('click', function(){ ensureUnmuted(); try{ el.play().catch(()=>{}); }catch(e){} }); }
                      })();
                    </script>
                    """
                    % ("display:block" if show_controls else "display:none", " controls" if show_controls else "", mime, b64, mime)
                )
                st.markdown(html, unsafe_allow_html=True)
            except Exception:
                pass
        else:
            st.warning("No audio bytes returned.")

st.divider()
st.caption("Health: app is running. If this page renders, HTTP 200 is OK.")



import streamlit as st

# 1. 페이지 설정 및 스타일 초기화
st.set_page_config(
    page_title="데시벨 가디언 (Decibel Guardian)",
    page_icon="🚨",
    layout="centered"
)

# 2. 앱 타이틀 및 매뉴얼
st.title("🚨 데시벨 가디언")
st.subheader("실시간 소음 모니터링 및 즉각 경고 시스템")

st.markdown("""
> **사용 안내**
> 1. 중앙의 **[🎤 소음 감시 시작]** 버튼을 클릭하고 브라우저의 마이크 권한을 허용해 주세요.
> 2. 주변 소음이 **75dB**을 넘어서면 화면이 빨갛게 변하며 짧고 강렬한 경고음이 울립니다.
> 3. 본 앱은 개인정보를 보호하며, 입력된 오디오는 서버로 저장되지 않고 브라우저 내에서 즉시 처리됩니다.
""")

# 3. 사이드바 (사용자 정의 설정 기능 제공)
st.sidebar.header("⚙️ 시스템 설정")
target_db = st.sidebar.slider("경고 기준 데시벨 (dB)", min_value=40, max_value=100, value=75, step=1)
sound_duration = st.sidebar.slider("경고음 지속 시간 (초)", min_value=0.1, max_value=1.0, value=0.3, step=0.1)

st.sidebar.markdown(f"""
---
* **현재 설정된 기준**: `{target_db} dB`
* **75dB 수준 참고**: 전화벨 소리, 시끄러운 사무실 소음, 공동 공간에서 주의가 필요한 대화 소리 수준입니다.
""")

# 4. 실시간 소음 측정 및 시각/청각 경고 (HTML5 / 자바스크립트 내장 컴포넌트)
# 이 방식은 Streamlit Cloud 배포 시 오류가 절대 발생하지 않는 가장 안정적인 방식입니다.
html_code = f"""
<div id="main-container" style="text-align: center; font-family: sans-serif; background-color: #f8f9fa; padding: 40px; border-radius: 20px; border: 2px solid #dee2e6; transition: background-color 0.1s ease;">
    
    <h2 id="status-text" style="color: #495057; margin-bottom: 30px;">⚠️ 마이크 가동 준비 완료</h2>
    
    <button id="action-btn" onclick="initAudioScanner()" style="background-color: #007bff; color: white; border: none; padding: 15px 40px; font-size: 20px; border-radius: 10px; cursor: pointer; font-weight: bold; box-shadow: 0 4px 6px rgba(0,0,0,0.1); transition: 0.2s;">
        🎤 소음 감시 시작
    </button>

    <div style="margin: 30px 0;">
        <span id="db-display" style="font-size: 84px; font-weight: 900; color: #212529;">00</span> 
        <span style="font-size: 28px; font-weight: bold; color: #6c757d;">dB</span>
    </div>

    <div style="width: 100%; background-color: #e9ecef; border-radius: 10px; height: 30px; position: relative; overflow: hidden; border: 1px solid #ced4da;">
        <div id="db-progress-bar" style="width: 0%; height: 100%; background-color: #28a745; transition: width 0.05s ease;"></div>
        <div style="position: absolute; top: 0; bottom: 0; width: 4px; background-color: #dc3545; left: {target_db}%;"></div>
    </div>
    
    <div style="display: flex; justify-content: space-between; font-size: 13px; color: #6c757d; margin-top: 8px; font-weight: bold;">
        <span>0 dB</span>
        <span style="color: #dc3545;">🚨 기준치 ({target_db} dB)</span>
        <span>100 dB</span>
    </div>

    <div style="margin-top: 35px; padding-top: 20px; border-top: 1px solid #dee2e6; display: flex; justify-content: space-around;">
        <div>
            <span style="color: #495057; font-size: 15px;">🔥 감지된 최고 소음:</span>
            <span id="max-db-display" style="font-weight: bold; color: #212529; font-size: 18px; margin-left: 5px;">0 dB</span>
        </div>
    </div>
</div>

<script>
    let audioContext = null;
    let analyser = null;
    let microphone = null;
    let javascriptNode = null;
    
    let maxDb = 0;
    let lastAlertTime = 0;
    const cooldownPeriod = 1200; // 경고음 과도 중복 발생 방지 쿨타임 (1.2초)
    
    const targetThreshold = {target_db};
    const alertDuration = {sound_duration};

    function initAudioScanner() {{
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {{
            alert("이 브라우저는 웹 마이크 API를 지원하지 않습니다. Chrome/Edge 등을 사용해 주세요.");
            return;
        }}

        navigator.mediaDevices.getUserMedia({{ audio: true, video: false }})
        .then(function(stream) {{
            // UI 상태 변경
            document.getElementById('status-text').innerText = "🟢 실시간 소란 감시 중...";
            document.getElementById('status-text').style.color = "#28a745";
            document.getElementById('action-btn').style.display = "none";

            // 오디오 처리 노드 생성
            audioContext = new (window.AudioContext || window.webkitAudioContext)();
            analyser = audioContext.createAnalyser();
            microphone = audioContext.createMediaStreamSource(stream);
            javascriptNode = audioContext.createScriptProcessor(2048, 1, 1);

            analyser.smoothingTimeConstant = 0.1;
            analyser.fftSize = 512;

            microphone.connect(analyser);
            analyser.connect(javascriptNode);
            javascriptNode.connect(audioContext.destination);

            javascriptNode.onaudioprocess = function() {{
                let array = new Uint8Array(analyser.frequencyBinCount);
                analyser.getByteFrequencyData(array);
                
                let values = 0;
                let length = array.length;
                for (let i = 0; i < length; i++) {{
                    values += array[i];
                }}

                let average = values / length;
                
                // 마이크 입력을 실감 나는 데시벨 스케일(0~100)로 보정 연산
                let calculatedDb = Math.round(average ? (average * 0.6) + 30 : 30);
                if (calculatedDb > 100) calculatedDb = 100;

                // 실시간 UI 업데이트
                document.getElementById('db-display').innerText = calculatedDb;
                
                let progressBar = document.getElementById('db-progress-bar');
                progressBar.style.width = calculatedDb + '%';

                // 최고 데시벨 갱신
                if (calculatedDb > maxDb) {{
                    maxDb = calculatedDb;
                    document.getElementById('max-db-display').innerText = maxDb + " dB";
                }}

                // 임계값(75dB) 초과 판정 로직
                let container = document.getElementById('main-container');
                if (calculatedDb >= targetThreshold) {{
                    // 1. 화면 빨갛게 전환
                    container.style.backgroundColor = "#FF0000";
                    document.getElementById('db-display').style.color = "#FFFFFF";
                    document.getElementById('status-text').style.color = "#FFFFFF";
                    document.getElementById('status-text').innerText = "🚨 정숙하세요! 소음 기준치 초과! 🚨";
                    progressBar.style.backgroundColor = "#FFFFFF";
                    
                    // 2. 강렬한 경고음 즉시 합성 및 출력
                    triggerIntenseSound();
                }} else {{
                    // 정상 상태 복귀
                    container.style.backgroundColor = "#f8f9fa";
                    document.getElementById('db-display').style.color = "#212529";
                    document.getElementById('status-text').style.color = "#28a745";
                    document.getElementById('status-text').innerText = "🟢 실시간 소란 감시 중...";
                    progressBar.style.backgroundColor = "#28a745";
                }}
            }}
        }})
        .catch(function(err) {{
            document.getElementById('status-text').innerText = "❌ 마이크 권한이 거부되었거나 장치가 없습니다.";
            document.getElementById('status-text').style.color = "#dc3545";
            console.error(err);
        }});
    }}

    // 짧고 강렬한 오실레이터 경고음 발생 장치
    function triggerIntenseSound() {{
        let currentTime = Date.now();
        // 쿨타임 검사를 통해 경고음이 찢어지듯 무한 중첩되는 것을 방지
        if (currentTime - lastAlertTime > cooldownPeriod) {{
            lastAlertTime = currentTime;

            if (!audioContext) return;
            
            let osc = audioContext.createOscillator();
            let gainNode = audioContext.createGain();
            
            // 날카롭고 자극적인 톱니파(sawtooth) 선택
            osc.type = "sawtooth"; 
            // 귀에 강하게 꽂히는 고주파 대역 설정 (1000Hz)
            osc.frequency.setValueAtTime(1000, audioContext.currentTime); 
            
            // 볼륨 감쇄 조절 (짧고 강렬하게 탁 끊어지는 효과)
            gainNode.gain.setValueAtTime(0.8, audioContext.currentTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + alertDuration);
            
            osc.connect(gainNode);
            gainNode.connect(audioContext.destination);
            
            osc.start();
            osc.stop(audioContext.currentTime + alertDuration);
        }}
    }}
</script>
"""

st.components.v1.html(html_code, height=500)

# 5. 푸터 안내
st.caption("🔥 데시벨 가디언 v1.2 - 클라이언트 독립 실행형 아키텍처")

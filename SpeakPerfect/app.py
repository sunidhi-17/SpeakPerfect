from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
import speech_recognition as sr
import pyttsx3
import difflib
import requests
from deep_translator import GoogleTranslator

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Replace with a secure key in production (e.g., os.urandom(24).hex())

# Define a simple language dictionary (code: name)
LANGUAGES = {
    'en': 'English',
    'es': 'Spanish',
    'fr': 'French',
    'de': 'German',
    'it': 'Italian',
    'hi': 'Hindi',
    'zh-cn': 'Chinese (Simplified)',
    'ja': 'Japanese',
    'ko': 'Korean',
    'ar': 'Arabic'
}

# Hardcoded user for simplicity (username: "user", password: "password")
USERS = {
    'user': 'password'
}

# Suggested words list
SUGGESTED_WORDS = [
    'hello', 'world', 'python', 'book', 'sun', 'moon', 'star', 'tree', 'river', 'mountain'
]

@app.route('/')
def index():
    if 'username' not in session:
        return redirect(url_for('login'))
    # Default to dark theme if not set
    theme = session.get('theme', 'dark')
    return render_template('index.html', languages=LANGUAGES, username=session['username'], suggested_words=SUGGESTED_WORDS, theme=theme)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username in USERS and USERS[username] == password:
            session['username'] = username
            session['theme'] = 'dark'  # Default theme on login
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    session.pop('theme', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/toggle-theme', methods=['POST'])
def toggle_theme():
    if 'username' not in session:
        return redirect(url_for('login'))
    current_theme = session.get('theme', 'dark')
    session['theme'] = 'light' if current_theme == 'dark' else 'dark'
    return jsonify({'theme': session['theme']})

@app.route('/speak', methods=['POST'])
def speak_word():
    try:
        word = request.json.get('word', '').strip()
        if not word:
            return jsonify({'error': 'Please enter a word or phrase.'}), 400
        
        # Initialize text-to-speech engine
        engine = pyttsx3.init()
        engine.say(word)
        engine.runAndWait()

        # Fetch word details (phonetic and meaning) from Free Dictionary API
        response = requests.get(f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}", timeout=5)
        phonetic = 'Not available'
        meaning = 'Not available'

        if response.status_code == 200:
            data = response.json()[0]
            phonetic = data.get('phonetic', 'Not available')
            meaning = data.get('meanings', [{}])[0].get('definitions', [{}])[0].get('definition', 'Not available')
            # Fallback for "brave" to avoid "Native American warrior" meaning
            if word.lower() == "brave" and "warrior" in meaning.lower():
                meaning = "Having or showing mental or moral strength to face danger."

        return jsonify({
            'message': f'Speaking: "{word}"',
            'target_phrase': word,
            'phonetic': phonetic,
            'meaning': meaning
        })
    except requests.RequestException as e:
        return jsonify({
            'message': f'Speaking: "{word}"',
            'target_phrase': word,
            'phonetic': 'Not available',
            'meaning': 'Not available'
        })
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/translate', methods=['POST'])
def translate_meaning():
    try:
        meaning = request.json.get('meaning', '').strip()
        lang_code = request.json.get('lang_code', 'en')
        if not meaning or lang_code == 'en':
            return jsonify({'translated_meaning': meaning})

        # Use deep_translator to translate the meaning
        translated = GoogleTranslator(source='en', target=lang_code).translate(meaning)
        return jsonify({'translated_meaning': translated})
    except Exception as e:
        return jsonify({'error': f'Translation error: {str(e)}'}), 500

@app.route('/evaluate', methods=['POST'])
def evaluate_pronunciation():
    try:
        target_phrase = request.json.get('target_phrase', '').strip()
        if not target_phrase:
            return jsonify({'error': 'No target phrase provided.'}), 400

        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            # Adjust for ambient noise
            recognizer.adjust_for_ambient_noise(source, duration=1)
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)

        spoken_text = recognizer.recognize_google(audio).lower()
        similarity = difflib.SequenceMatcher(None, spoken_text, target_phrase.lower()).ratio()
        score = int(similarity * 100)  # Convert to percentage

        if score >= 85:
            feedback = "Great job! Your pronunciation is very accurate."
        elif score >= 60:
            feedback = "Good effort! You're close, but try to refine your pronunciation."
        else:
            feedback = "Needs improvement. Listen to the target phrase and try again."

        return jsonify({
            'spoken_text': spoken_text,
            'score': score,
            'feedback': feedback
        })
    except sr.UnknownValueError:
        return jsonify({'error': 'Could not understand the audio. Please try again.'}), 400
    except sr.RequestError as e:
        return jsonify({'error': f'API request failed: {e}'}), 500
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
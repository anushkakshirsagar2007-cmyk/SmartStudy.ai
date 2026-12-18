import os
from flask import Blueprint, abort, current_app, render_template, request, Response, send_from_directory

main_bp = Blueprint('main', __name__)

STUDY_GUIDES = [
    {
        'slug': 'turn-notes-into-a-self-test',
        'title': 'Turn class notes into a self-test',
        'description': 'A practical workflow for writing questions from your notes, checking what you remember, and correcting gaps.',
        'read_time': '6 minute read',
        'sections': [
            {
                'heading': 'Choose one small outcome',
                'paragraphs': [
                    'Pick a single lecture, chapter section, or problem type. Decide what you should be able to explain or solve when you finish. A narrow target makes it easier to tell whether your review worked.'
                ],
            },
            {
                'heading': 'Write questions before rereading',
                'paragraphs': [
                    'Use headings, diagrams, and worked examples as prompts. Turn them into questions that ask for a reason, a sequence, a comparison, or an example. Keep the source closed while you try an answer.'
                ],
                'steps': [
                    'What is the main idea in this section?',
                    'What steps or causes lead to the result?',
                    'How is this different from the nearby concept?',
                    'What example would show that I understand it?',
                ],
            },
            {
                'heading': 'Check against the source',
                'paragraphs': [
                    'After attempting the questions, reopen the notes and check each answer. Mark the exact missing detail or mistaken link; do not copy the whole page again. Rewrite only the part that would make your answer accurate.'
                ],
                'example': {
                    'prompt': 'What drives ATP synthase during oxidative phosphorylation?',
                    'answer': 'Protons flow down their electrochemical gradient through ATP synthase, providing the energy for ATP production.',
                },
            },
            {
                'heading': 'Finish by testing the gaps',
                'paragraphs': [
                    'Close the notes and answer the questions you missed one more time. Keep those questions for a later review, and stop when you can give a clear answer in your own words. This is a practical study routine, not a guarantee of a particular grade.'
                ],
            },
        ],
    },
    {
        'slug': 'build-useful-flashcards',
        'title': 'Build flashcards that test one idea',
        'description': 'Make clearer question-and-answer cards from course material, with examples of prompts that are easy to review.',
        'read_time': '5 minute read',
        'sections': [
            {
                'heading': 'Keep each card focused',
                'paragraphs': [
                    'A card should ask for one piece of information or one short relationship. If the answer becomes a paragraph, split it into smaller prompts. Include enough context on the front that you know which topic the card is testing.'
                ],
                'example': {
                    'prompt': 'Front: Where does glycolysis take place?',
                    'answer': 'Back: In the cytosol.',
                },
            },
            {
                'heading': 'Ask for meaning, not just a label',
                'paragraphs': [
                    'Definitions are useful, but a deck made only of vocabulary can miss how ideas fit together. Add questions about causes, steps, contrasts, and when to use a method. Use the wording and level of detail expected in your course.'
                ],
                'steps': [
                    'Replace “Explain cellular respiration” with a question about one stage or relationship.',
                    'For a process, make separate cards for its location, inputs, outputs, and purpose.',
                    'For similar terms, ask for one specific difference rather than “compare everything.”',
                ],
            },
            {
                'heading': 'Write answers you can check',
                'paragraphs': [
                    'Keep the back short enough to judge quickly, but include a key condition when leaving it out would make the answer misleading. Verify each fact against your class material, especially equations, dates, and exceptions.'
                ],
            },
            {
                'heading': 'Review with an honest rating',
                'paragraphs': [
                    'Try to answer before flipping the card. Mark a correct but hesitant answer as uncertain, and return to it sooner than a card you recalled clearly. A simple starting routine is to review difficult cards later the same day and again on another day; adjust the timing to your course schedule.'
                ],
            },
        ],
    },
    {
        'slug': 'plan-a-focused-study-session',
        'title': 'Plan a focused 45-minute study session',
        'description': 'A flexible session plan that makes room for practice, checking mistakes, and deciding what to do next.',
        'read_time': '5 minute read',
        'sections': [
            {
                'heading': 'Set a finish line',
                'paragraphs': [
                    'Before you start, write one result you can demonstrate at the end: solve three problems, explain a process without notes, or answer a short set of questions. “Study biology” is too broad to guide a single session.'
                ],
            },
            {
                'heading': 'Use the time in short blocks',
                'paragraphs': [
                    'Treat this schedule as a starting point. Change the blocks to fit the task; a difficult problem set may need more practice time, while a short reading may need less.'
                ],
                'steps': [
                    '5 minutes: choose the target, gather the relevant notes, and put away unrelated tabs.',
                    '20 minutes: work from memory or solve problems before checking the answer.',
                    '10 minutes: compare your work with the source and identify where your reasoning changed.',
                    '5 minutes: retry the missed question or explain the unclear point in your own words.',
                    '5 minutes: record what is complete and choose the next small target.',
                ],
            },
            {
                'heading': 'Make mistakes useful',
                'paragraphs': [
                    'When an answer is wrong, identify the kind of gap: a missing fact, a misunderstood step, or a question you read too quickly. Correct that specific gap, then try a similar prompt without looking. If you are stuck, use the relevant notes to get unstuck rather than repeatedly guessing.'
                ],
            },
            {
                'heading': 'Close the loop',
                'paragraphs': [
                    'End with a short note to your future self: what you can now do, what still needs work, and which page or question to start with next time. This makes it easier to resume without spending the first few minutes deciding where to begin.'
                ],
            },
        ],
    },
]

def _site_url():
    return (os.environ.get('SITE_URL') or request.url_root).rstrip('/')

@main_bp.app_context_processor
def inject_site():
    return {'site_url': _site_url(),
            'support_email': current_app.config['CONTACT_EMAIL']}

@main_bp.route('/')
def index():
    return render_template('index.html')

@main_bp.route('/pricing')
def pricing():
    """Public pricing page (no login required)."""
    return render_template('pricing.html')

@main_bp.route('/resources')
def resources():
    return render_template('resources/index.html', guides=STUDY_GUIDES)

@main_bp.route('/resources/<slug>')
def resource_article(slug):
    guide = next((item for item in STUDY_GUIDES if item['slug'] == slug), None)
    if guide is None:
        abort(404)
    return render_template('resources/article.html', guide=guide)

@main_bp.route('/terms')
def terms():
    return render_template('legal.html', page='terms')

@main_bp.route('/privacy')
def privacy():
    return render_template('legal.html', page='privacy')

@main_bp.route('/refund')
def refund():
    return render_template('legal.html', page='refund')

@main_bp.route('/favicon.ico')
def favicon():
    return send_from_directory(
        os.path.join(current_app.static_folder, 'images'),
        'favicon.ico',
        mimetype='image/vnd.microsoft.icon'
    )

@main_bp.route('/googlee6eb1f6d096a6024.html')
def google_site_verification():
    return send_from_directory(
        os.path.join(current_app.root_path, 'public'),
        'googlee6eb1f6d096a6024.html',
        mimetype='text/html'
    )

@main_bp.route('/ads.txt')
def ads_txt():
    return send_from_directory(
        os.path.join(current_app.root_path, 'public'),
        'ads.txt',
        mimetype='text/plain'
    )

@main_bp.route('/robots.txt')
def robots():
    body = ("User-agent: *\nAllow: /\n"
            "Disallow: /student/\nDisallow: /admin/\nDisallow: /api/\nDisallow: /payment/\nDisallow: /auth/login\n"
            f"Sitemap: {_site_url()}/sitemap.xml\n")
    return Response(body, mimetype='text/plain')

@main_bp.route('/sitemap.xml')
def sitemap():
    base = _site_url()
    paths = ['/', '/pricing', '/auth/register', '/terms', '/privacy', '/refund']
    paths.extend(f"/resources/{guide['slug']}" for guide in STUDY_GUIDES)
    paths.append('/resources')
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    xml += ''.join(f'  <url><loc>{base}{x}</loc></url>\n' for x in paths) + '</urlset>\n'
    return Response(xml, mimetype='application/xml')

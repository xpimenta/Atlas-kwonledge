"""Synthetic example, reusing the existing A02 curriculum fixture. No native model run."""
import importlib.util
import json
from pathlib import Path
from contracts.assessment.diagnostic import Diagnostic, VERSION
from contracts.assessment.diagnostic import verified_context
from contracts.curriculum import publication
from contracts.extraction.contract import encode, sha

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('a02_curriculum_fixture', ROOT / 'tests/curriculum/test_publication.py')
fixtures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixtures)


def setup():
    fixture = fixtures.PublicationTests()
    fixture.setUp()
    review_digest = fixture.review()['review_sha256']  # SIMULATED A02 approval, not runtime evidence.
    validated = publication.publish_knowledge(fixture.root, fixture.request, review_digest, fixtures.DATA_CLASS)
    auth = fixture.authorize_curriculum(validated)
    request = publication.prepare(fixture.root, fixture.request, review_digest, fixtures.DATA_CLASS, auth)
    curriculum = publication.persist(fixture.root, publication.curriculum_path(request),
                                     encode(publication.project(request, fixture.draft(request), fixture.request['sources'])))
    assignment = {'contract_version': VERSION, 'assignment_id': 'A075-DIAG-001',
                  'binding': {'contract_version': VERSION, 'learner_id': 'synthetic-a', 'goal_id': 'ai901-a'},
                  'data_class': 'authorized-synthetic', 'knowledge': {k: validated[k] for k in ('artifact_path', 'artifact_sha256')},
                  'curriculum': {k: curriculum[k] for k in ('artifact_path', 'artifact_sha256')},
                  'evidence_status': 'simulated-approval', 'competency': 'AI-901 / speech recognition and speech synthesis'}
    registry = json.loads((ROOT / 'tests/identity/fixtures/registry.json').read_text())
    loader = lambda: verified_context(fixture.root, fixture.request, review_digest, fixtures.DATA_CLASS, auth)
    return fixture, registry, assignment, loader


def generate(assignment, knowledge, curriculum):
    """Predetermined design fixture replacing native generation ONLY for offline testing."""
    support = knowledge['raw_candidate']['text']
    specs = [
        ('q1', 'recall', 'Name the capability that transcribes a recorded utterance into text. State its output.',
         'Speech recognition; a text transcript.', ['Identifies speech recognition.', 'Identifies text transcript as output.']),
        ('q2', 'understanding', 'Explain in your own words what changes between input and output when a recorded utterance is transcribed.',
         'Spoken input is represented as written text; the output is a transcript of the utterance.',
         ['Explains spoken input becomes written text.', 'Explains the transcript represents the utterance.']),
        ('q3', 'application', 'A team has a recorded utterance and needs a written record. Propose the operation and explain why it meets this need.',
         'Use speech recognition on the recording to generate a text transcript for the written record.',
         ['Selects speech recognition on the recording.', 'Justifies that a text transcript meets the written-record need.'])]
    return {'contract_version': VERSION, 'assignment_id': assignment['assignment_id'], 'binding': assignment['binding'],
            'assignment_sha256': sha(encode(assignment)),
            'items': [{'item_id': iid, 'dimension': dim, 'objective_id': 'recognition', 'prompt': prompt,
                       'support': support, 'unambiguous': True} for iid, dim, prompt, _, _ in specs],
            'keys': {iid: {'expected_answer': answer, 'criteria': [
                {'criterion_id': 'c'+str(i+1), 'requirement': text, 'support': support}
                for i, text in enumerate(criteria)]} for iid, _, _, answer, criteria in specs}}


ANSWERS = {'q1': 'Speech recognition produces a text transcript.',
           'q2': 'The recording becomes another audio file; it does not represent the utterance as text.',
           'q3': 'Use speech recognition on the recording. I cannot explain how the output meets the need.'}
EXPECTATIONS = {'q1': [True, True], 'q2': [False, False], 'q3': [True, False]}


def judge(plan, responses):
    """Predetermined grading expectations, established before submission; NOT a grader."""
    return {'contract_version': VERSION, 'keyset_sha256': sha(encode(plan)), 'responses_sha256': sha(encode(responses)),
            'unambiguous': True, 'items': {iid: {
                'c'+str(i+1): {'met': met, 'quote': text, 'rationale':
                              'The synthetic answer meets this pre-established criterion.' if met else
                              'The synthetic answer does not establish this pre-established criterion.'}
                for i, met in enumerate(EXPECTATIONS[iid])} for iid, text in responses['answers'].items()}}


def main():
    fixture, registry, assignment, loader = setup()
    try:
        diagnostic = Diagnostic(fixture.root, lambda: registry, 'synthetic-operator', assignment, loader, 'simulated-approval')
        assessment = diagnostic.freeze(generate)
        responses = {**diagnostic.base, 'assessment_sha256': sha(encode(assessment)), 'answers': ANSWERS}
        receipt = diagnostic.submit(responses)
        handoff = diagnostic.complete(judge, receipt['artifact_sha256'])
        result = diagnostic.read('result', 'result')
        print(json.dumps({'evidence_status': 'simulated-approval', 'native_execution': 'not-executed',
                          'expected_scores': [2, 0, 1], 'result': result, 'handoff': handoff}, indent=2, ensure_ascii=False))
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

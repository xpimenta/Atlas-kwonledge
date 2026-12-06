"""Offline packet completeness and exact existing consumer regression."""
from copy import deepcopy
from jsonschema import Draft202012Validator, ValidationError
from contracts.assessment import semantic_packets as S, prospective as P
from contracts.extraction.contract import Rejected, encode
import json
import subprocess
import sys
import unittest
import test_targeted as targeted


class PacketTests(unittest.TestCase):
    setUp = targeted.TargetedTests.setUp
    generate = targeted.TargetedTests.generate
    responses = targeted.TargetedTests.responses
    judge = targeted.TargetedTests.judge

    def cli(self, command, digest=None):
        arguments = []
        values = {'registry': self.f.a02.registry, 'assignment': self.f.assignment,
                  'scope-authorization': self.f.scope, 'upstream': self.f.inputs,
                  'prospective-verification': self.p.inputs}
        for name, value in values.items():
            target = self.d.root / (name + '.json')
            target.write_bytes(encode(value))
            arguments.extend(['--' + name, str(target)])
        if digest:
            arguments.extend(['--responses-sha256', digest])
        process = subprocess.run([sys.executable, '-B', '-m', 'contracts.assessment.diagnostic',
            command, '--workspace-root', str(self.d.root), '--principal', 'synthetic-operator',
            '--evidence-status', 'simulated-approval', *arguments], capture_output=True, timeout=60)
        self.assertEqual(0, process.returncode, process.stderr.decode())
        return json.loads(process.stdout)

    def test_complete_packets_and_exact_consumers(self):
        data = self.d.generation_input()
        generation = S.packet('generation', data)
        self.assertEqual(generation, self.cli('prepare'))
        keys = self.generate(data['assignment'], data['knowledge'], data['curriculum'])
        Draft202012Validator(generation['output_schema']).validate(keys)
        self.d.check_keys(keys, data['knowledge'], data['curriculum'])
        assessment = self.d.freeze(lambda *_: keys)
        selection = S.packet('selection', P.selection_input(self.d))
        self.assertEqual(selection, self.cli('membership-input'))
        decisions = self.p.select(selection['data']['rubric'], selection['data']['rules'])
        Draft202012Validator(selection['output_schema']).validate(decisions)
        self.d.freeze_membership(lambda *_: decisions)
        submitted = self.d.submit(self.responses(assessment, {'q1': 'synthetic answer'}))
        grading = S.packet('grading', self.d.grading_input(submitted['artifact_sha256']))
        self.assertEqual(grading, self.cli('grade-input', submitted['artifact_sha256']))
        judgments = self.judge(grading['data']['keyset'], grading['data']['responses'])
        Draft202012Validator(grading['output_schema']).validate(judgments)
        self.d.complete(lambda *_: judgments, submitted['artifact_sha256'])
        self.assertEqual({'existing_handoff'}, set(self.cli('grade-input', submitted['artifact_sha256'])))
        self.assertEqual({'existing_assessment'}, set(self.cli('prepare')))
        self.assertEqual({'existing_receipt'}, set(self.cli('membership-input')))
        self.assertIn('met', grading['output_schema']['properties']['items']['additionalProperties']['additionalProperties']['properties'])
        for packet in (generation, selection, grading):
            self.assertNotIn('$ref', str(packet['output_schema']))
            for field in ('threshold', 'hypothesis', 'expected_outcomes', 'previous_grades', 'learner_history'):
                self.assertNotIn(field, str(packet['output_schema']))
            for mutate in (lambda p: p.pop('instructions'),
                           lambda p: p.update(instructions='incomplete'),
                           lambda p: p.update(output_schema={}),
                           lambda p: p['data'].pop(next(iter(p['data']))),
                           lambda p: p['data'].update(previous_grades=[])):
                bad = deepcopy(packet); mutate(bad)
                with self.assertRaises(Rejected): S.check(bad)
        bad = deepcopy(selection)
        bad['data']['rules']['threshold'] = 0.5
        with self.assertRaises(Rejected): S.check(bad)
        bad = deepcopy(grading)
        bad['data']['responses_sha256'] = '0' * 64
        with self.assertRaises(Rejected): S.check(bad)
        bad = deepcopy(judgments)
        bad['items']['q1']['c0'].pop('met')
        with self.assertRaises(ValidationError): Draft202012Validator(grading['output_schema']).validate(bad)

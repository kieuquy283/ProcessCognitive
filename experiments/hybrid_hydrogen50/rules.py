"""Weak candidate signals only. No rule alone creates a final Wang label."""
import re


def candidates(text, previous_ai):
    text=text.strip().lower()
    result=[]
    if re.fullmatch(r'thanks[.! ]*|thank you[.! ]*',text):
        result.append(dict(rule_id='receipt-v1',candidates=['AP','A'],
                           boundary=True,reason='Courtesy receipt requires contextual distinction'))
    if re.search(r'\b(check|correct|right|wrong)\b',text):
        result.append(dict(rule_id='evaluation-candidate-v1',candidates=['EVQ','FB','C'],
                           boundary=True,reason='Evaluation vocabulary is only a weak signal'))
    if re.search(r'\b(do not understand|don.t understand|confused)\b',text):
        result.append(dict(rule_id='understanding-candidate-v1',candidates=['RFN'],
                           boundary=False,reason='Potential self-reported gap, semantic model must decide'))
    if re.search(r'\b(why|because)\b',text):
        result.append(dict(rule_id='reasoning-candidate-v1',candidates=['REQ','RE'],
                           boundary=True,reason='Reasoning marker alone does not identify dialogue function'))
    if previous_ai.strip().endswith('?') and len(text.split())<=5:
        result.append(dict(rule_id='short-answer-after-question-v2',candidates=['C','P','RE','A','AP','RFN'],boundary=True,reason='Short response needs task and question interpretation'))
    if re.search(r'\b(actually|correction|i meant)\b',text):
        result.append(dict(rule_id='self-correction-v2',candidates=['C','P','RE','RF'],boundary=True,reason='Correction may express several Wang functions'))
    if re.search(r'\b(next question|next problem|just the answer|be concise)\b',text):
        result.append(dict(rule_id='task-navigation-v2',candidates=['PQ','REQ','OT'],boundary=True,reason='Task or response control needs semantic adjudication'))
    return result


def route(status, code, probability, margin, support, signals, config):
    if status!='EXACT_FIT':
        return 'HYDROGEN','Fit status needs semantic adjudication'
    if support<config['minimum_examples_per_label']:
        return 'HYDROGEN','Sparse or unseen class'
    if probability<config['semantic_probability'] or margin<config['semantic_margin']:
        return 'HYDROGEN','Uncalibrated score below fixed operating threshold'
    if any(s['boundary'] or code not in s['candidates'] for s in signals):
        return 'HYDROGEN','Rule conflict or known boundary'
    return ('SEMANTIC_RULE' if signals else 'SEMANTIC'),'Provisional semantic acceptance, not verified accuracy'

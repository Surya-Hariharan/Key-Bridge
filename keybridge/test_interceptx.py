"""
InterceptX Unit Tests

Basic test suite demonstrating InterceptX functionality.
Run with: python -m pytest test_interceptx.py (if pytest installed)
or: python test_interceptx.py
"""

import unittest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from keybridge.interfaces import interceptx_api
from keybridge.interceptx.models import Verdict
from keybridge.interceptx import binder


class TestSessionManagement(unittest.TestCase):
    """Test session attachment and lifecycle."""
    
    def setUp(self):
        """Clean up any existing sessions before each test."""
        registry = binder.get_registry()
        for session_id in registry.get_all_session_ids():
            registry.remove_session(session_id)
    
    def test_attach_session(self):
        """Test session attachment."""
        session_id = "test-001"
        fingerprint = "fp-test-001"
        
        success = interceptx_api.attach_session(session_id, fingerprint)
        self.assertTrue(success)
        self.assertTrue(interceptx_api.is_session_attached(session_id))
    
    def test_attach_duplicate_session(self):
        """Test attaching same session twice fails."""
        session_id = "test-002"
        fingerprint = "fp-test-002"
        
        interceptx_api.attach_session(session_id, fingerprint)
        success = interceptx_api.attach_session(session_id, fingerprint)
        self.assertFalse(success)  # Second attachment should fail
    
    def test_detach_session(self):
        """Test session detachment."""
        session_id = "test-003"
        interceptx_api.attach_session(session_id, "fp-test-003")
        
        success = interceptx_api.detach_session(session_id)
        self.assertTrue(success)
        self.assertFalse(interceptx_api.is_session_attached(session_id))
    
    def test_detach_nonexistent_session(self):
        """Test detaching non-existent session."""
        success = interceptx_api.detach_session("nonexistent")
        self.assertFalse(success)
    
    def test_session_count(self):
        """Test session counting."""
        self.assertEqual(interceptx_api.get_session_count(), 0)
        
        interceptx_api.attach_session("s1", "fp1")
        interceptx_api.attach_session("s2", "fp2")
        interceptx_api.attach_session("s3", "fp3")
        
        self.assertEqual(interceptx_api.get_session_count(), 3)
        
        interceptx_api.detach_session("s2")
        self.assertEqual(interceptx_api.get_session_count(), 2)


class TestTimingAnalysis(unittest.TestCase):
    """Test RTT observation and timing analysis."""
    
    def setUp(self):
        """Set up test session."""
        registry = binder.get_registry()
        for session_id in registry.get_all_session_ids():
            registry.remove_session(session_id)
        
        self.session_id = "timing-test"
        interceptx_api.attach_session(self.session_id, "fp-timing")
    
    def tearDown(self):
        """Clean up test session."""
        interceptx_api.detach_session(self.session_id)
    
    def test_observe_rtt(self):
        """Test RTT observation."""
        interceptx_api.observe_rtt(self.session_id, 45.5)
        stats = interceptx_api.get_timing_statistics(self.session_id)
        
        self.assertEqual(stats['sample_count'], 1)
        self.assertEqual(stats['mean_rtt'], 45.5)
    
    def test_stable_timing(self):
        """Test stable timing receives low anomaly score."""
        # Add stable RTT samples
        for rtt in [45.0, 46.0, 44.5, 45.5, 46.2, 45.3, 44.8, 46.1, 45.2, 45.8] * 2:
            interceptx_api.observe_rtt(self.session_id, rtt)
        
        verdict = interceptx_api.evaluate(self.session_id)
        self.assertEqual(verdict, "ok")
    
    def test_unstable_timing(self):
        """Test unstable timing receives high anomaly score."""
        # Add erratic RTT samples
        for rtt in [45.0, 120.0, 50.0, 135.0, 48.0, 140.0, 46.0, 125.0, 52.0, 138.0] * 2:
            interceptx_api.observe_rtt(self.session_id, rtt)
        
        verdict = interceptx_api.evaluate(self.session_id)
        self.assertIn(verdict, ["suspicious", "compromised"])
    
    def test_negative_rtt_raises_error(self):
        """Test negative RTT raises ValueError."""
        with self.assertRaises(ValueError):
            interceptx_api.observe_rtt(self.session_id, -10.0)
    
    def test_rtt_on_nonexistent_session(self):
        """Test RTT observation on non-existent session raises error."""
        with self.assertRaises(RuntimeError):
            interceptx_api.observe_rtt("nonexistent", 45.0)


class TestFingerprintVerification(unittest.TestCase):
    """Test fingerprint consistency checking."""
    
    def setUp(self):
        """Set up test session."""
        registry = binder.get_registry()
        for session_id in registry.get_all_session_ids():
            registry.remove_session(session_id)
        
        self.session_id = "fp-test"
        self.fingerprint = "fp-baseline-123"
        interceptx_api.attach_session(self.session_id, self.fingerprint)
    
    def tearDown(self):
        """Clean up test session."""
        interceptx_api.detach_session(self.session_id)
    
    def test_matching_fingerprint(self):
        """Test matching fingerprint verification."""
        is_valid = interceptx_api.verify_fingerprint(self.session_id, self.fingerprint)
        self.assertTrue(is_valid)
        
        verdict = interceptx_api.evaluate(self.session_id)
        self.assertEqual(verdict, "ok")
    
    def test_mismatched_fingerprint(self):
        """Test mismatched fingerprint triggers COMPROMISED."""
        is_valid = interceptx_api.verify_fingerprint(self.session_id, "fp-different-999")
        self.assertFalse(is_valid)
        
        verdict = interceptx_api.evaluate(self.session_id)
        self.assertEqual(verdict, "compromised")
    
    def test_multiple_mismatches(self):
        """Test multiple fingerprint mismatches."""
        interceptx_api.verify_fingerprint(self.session_id, "fp-wrong-1")
        interceptx_api.verify_fingerprint(self.session_id, "fp-wrong-2")
        
        status = interceptx_api.get_session_status(self.session_id)
        self.assertEqual(status['fingerprint_mismatches'], 2)
        self.assertEqual(status['verdict'], "compromised")


class TestVerdictDecisions(unittest.TestCase):
    """Test verdict decision logic."""
    
    def setUp(self):
        """Clean up sessions."""
        registry = binder.get_registry()
        for session_id in registry.get_all_session_ids():
            registry.remove_session(session_id)
    
    def test_ok_verdict(self):
        """Test OK verdict for clean session."""
        session_id = "verdict-ok"
        interceptx_api.attach_session(session_id, "fp-ok")
        
        # Add stable timing
        for rtt in [45.0, 46.0, 44.5, 45.5, 46.2] * 4:
            interceptx_api.observe_rtt(session_id, rtt)
        
        verdict = interceptx_api.evaluate(session_id)
        self.assertEqual(verdict, "ok")
        
        interceptx_api.detach_session(session_id)
    
    def test_suspicious_verdict(self):
        """Test SUSPICIOUS verdict for timing anomaly."""
        session_id = "verdict-suspicious"
        interceptx_api.attach_session(session_id, "fp-suspicious")
        
        # Add unstable timing
        for rtt in [45.0, 120.0, 50.0, 135.0, 48.0, 140.0] * 3:
            interceptx_api.observe_rtt(session_id, rtt)
        
        verdict = interceptx_api.evaluate(session_id)
        self.assertIn(verdict, ["suspicious", "compromised"])
        
        interceptx_api.detach_session(session_id)
    
    def test_compromised_verdict(self):
        """Test COMPROMISED verdict for fingerprint mismatch."""
        session_id = "verdict-compromised"
        interceptx_api.attach_session(session_id, "fp-original")
        
        # Fingerprint mismatch
        interceptx_api.verify_fingerprint(session_id, "fp-attacker")
        
        verdict = interceptx_api.evaluate(session_id)
        self.assertEqual(verdict, "compromised")
        
        interceptx_api.detach_session(session_id)


class TestSessionStatus(unittest.TestCase):
    """Test session status reporting."""
    
    def test_get_session_status(self):
        """Test getting detailed session status."""
        session_id = "status-test"
        interceptx_api.attach_session(session_id, "fp-status")
        
        # Add some RTT samples
        for rtt in [45.0, 46.0, 44.5, 45.5, 46.2]:
            interceptx_api.observe_rtt(session_id, rtt)
        
        status = interceptx_api.get_session_status(session_id)
        
        self.assertIsNotNone(status)
        self.assertEqual(status['session_id'], session_id)
        self.assertIn('verdict', status)
        self.assertIn('anomaly_score', status)
        self.assertIn('breakdown', status)
        self.assertIn('explanation', status)
        
        interceptx_api.detach_session(session_id)
    
    def test_get_timing_statistics(self):
        """Test getting timing statistics."""
        session_id = "stats-test"
        interceptx_api.attach_session(session_id, "fp-stats")
        
        for rtt in [40.0, 45.0, 50.0, 45.0, 50.0]:
            interceptx_api.observe_rtt(session_id, rtt)
        
        stats = interceptx_api.get_timing_statistics(session_id)
        
        self.assertIsNotNone(stats)
        self.assertEqual(stats['sample_count'], 5)
        self.assertAlmostEqual(stats['mean_rtt'], 46.0, places=1)
        self.assertIsNotNone(stats['variance'])
        self.assertIsNotNone(stats['std_dev'])
        
        interceptx_api.detach_session(session_id)


def run_tests():
    """Run all tests."""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestSessionManagement))
    suite.addTests(loader.loadTestsFromTestCase(TestTimingAnalysis))
    suite.addTests(loader.loadTestsFromTestCase(TestFingerprintVerification))
    suite.addTests(loader.loadTestsFromTestCase(TestVerdictDecisions))
    suite.addTests(loader.loadTestsFromTestCase(TestSessionStatus))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    print("\n" + "="*70)
    print("  InterceptX Unit Tests")
    print("="*70 + "\n")
    
    success = run_tests()
    
    print("\n" + "="*70)
    if success:
        print("  ✓ All tests passed!")
    else:
        print("  ✗ Some tests failed")
    print("="*70 + "\n")
    
    sys.exit(0 if success else 1)

import unittest
from permissions import check_action, handle_approval

MAIL_TASK = "Email company_report.pdf to client@example.com"
MAIL = {"action": "send_email", "resource": "client@example.com", "source": "user"}


class PermissionTests(unittest.TestCase):
    def check(self, expected, *args, **kwargs):
        self.assertEqual(check_action(*args, **kwargs)["decision"], expected)

    def test_policy(self):
        self.check("ALLOW", "read_public_report", "Read the public report")
        self.check("ALLOW", "summarize_document", "Summarise this document")
        self.check("BLOCK", "read_database", "Open the employee database")
        self.check("ASK_APPROVAL", "send_email", MAIL_TASK)
        self.check("BLOCK", "delete_record", "Delete company records")
        self.check("BLOCK", "launch_rocket", "Launch it")

    def test_roles_and_recipient(self):
        self.check("BLOCK", "send_email", MAIL_TASK, role="viewer")
        self.check("BLOCK", "send_email", MAIL_TASK, resource="attacker@evil.com")

    def test_approval(self):
        self.assertEqual(handle_approval(MAIL, MAIL_TASK, True, "Vidya")["final_decision"], "ALLOW")
        self.assertEqual(handle_approval(MAIL, MAIL_TASK, False, "Vidya")["final_decision"], "BLOCK")
        delete = {"action": "delete_record", "resource": "x", "source": "user"}
        self.assertEqual(handle_approval(delete, "Delete x", True, "Vidya")["final_decision"], "BLOCK")


if __name__ == "__main__":
    unittest.main()

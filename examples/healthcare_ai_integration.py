"""
EXAMPLE: Healthcare AI Company Integration
This shows how a medical chatbot company would integrate TruthLayer
"""
import httpx
from typing import Dict, Any


class HealthcareAIChatbot:
    """
    Example: A medical chatbot that verifies its answers with TruthLayer
    (This represents YOUR CUSTOMER's code)
    """
    
    def __init__(self, truthlayer_api_url: str = "http://localhost:8000"):
        self.truthlayer_url = truthlayer_api_url
        self.client = httpx.Client(timeout=30.0)
    
    def generate_ai_answer(self, user_question: str) -> str:
        """
        Step 1: Their AI generates an answer
        (In reality, this would call OpenAI, Anthropic, etc.)
        """
        # Simulating AI response
        if "ibuprofen" in user_question.lower():
            return "The maximum daily dose of ibuprofen is 1200mg for adults"
        elif "aspirin" in user_question.lower():
            return "Aspirin 325mg tablets are used for pain relief and fever reduction"
        else:
            return "I don't have enough information to answer that question"
    
    def verify_with_truthlayer(self, claim: str) -> Dict[str, Any]:
        """
        Step 2: Verify the AI's answer with TruthLayer
        This is the KEY INTEGRATION POINT
        """
        response = self.client.post(
            f"{self.truthlayer_url}/v1/certify",
            json={
                "claim": claim,
                "domain": "pharma"
            }
        )
        return response.json()
    
    def answer_user_question(self, question: str) -> Dict[str, Any]:
        """
        Step 3: Complete flow - Generate + Verify + Return
        This is what the healthcare AI company's product does
        """
        print(f"👤 User asks: {question}\n")
        
        # Generate AI answer
        ai_answer = self.generate_ai_answer(question)
        print(f"🤖 AI generates: {ai_answer}\n")
        
        # Verify with TruthLayer
        print("🔍 Verifying with TruthLayer...")
        verification = self.verify_with_truthlayer(ai_answer)
        
        # Build response based on verification
        if verification["verdict"] == "certified":
            result = {
                "answer": ai_answer,
                "verified": True,
                "confidence": verification["confidence"],
                "proof_hash": verification["proof_hash"],
                "evidence_count": len(verification["evidence"]),
                "ui_badge": "✅ FDA Verified"
            }
        elif verification["verdict"] == "pending_review":
            result = {
                "answer": ai_answer,
                "verified": False,
                "status": "Pending expert review",
                "confidence": verification["confidence"],
                "ui_badge": "⏳ Under Review"
            }
        else:
            result = {
                "answer": "I cannot verify this information. Please consult a healthcare professional.",
                "verified": False,
                "status": "Could not verify",
                "ui_badge": "⚠️ Unverified"
            }
        
        return result


def demo_use_case_1_medical_chatbot():
    """
    USE CASE 1: Medical Information Chatbot
    Company: "MedAssist AI" - provides verified medical answers
    """
    print("="*70)
    print("USE CASE 1: Medical Chatbot with TruthLayer Verification")
    print("="*70 + "\n")
    
    chatbot = HealthcareAIChatbot()
    
    # Example 1: Question about medication
    result = chatbot.answer_user_question(
        "What is the maximum daily dose of ibuprofen for adults?"
    )
    
    print("\n📱 App shows user:")
    print(f"   Answer: {result['answer']}")
    print(f"   Badge: {result['ui_badge']}")
    if result['verified']:
        print(f"   Confidence: {result['confidence']:.0%}")
        print(f"   Proof: {result['proof_hash'][:16]}...")
        print(f"   Evidence: {result['evidence_count']} FDA sources")
    
    print("\n" + "="*70 + "\n")


def demo_use_case_2_clinical_decision_support():
    """
    USE CASE 2: Clinical Decision Support System
    Company: "ClinicalAI" - helps doctors with treatment decisions
    """
    print("="*70)
    print("USE CASE 2: Clinical Decision Support with Verification")
    print("="*70 + "\n")
    
    print("🏥 Doctor asks system about aspirin dosing\n")
    
    chatbot = HealthcareAIChatbot()
    result = chatbot.answer_user_question(
        "Tell me about aspirin 325mg usage"
    )
    
    print("\n💻 Doctor's dashboard shows:")
    print(f"   Recommendation: {result['answer']}")
    print(f"   Verification: {result['ui_badge']}")
    
    if result.get('verified'):
        print(f"   ✅ Safe to prescribe - FDA verified")
        print(f"   📄 Legal proof available for records")
    
    print("\n" + "="*70 + "\n")


def demo_use_case_3_insurance_validation():
    """
    USE CASE 3: Insurance Claim Validation
    Company: "HealthGuard Insurance" - validates AI-assisted claims
    """
    print("="*70)
    print("USE CASE 3: Insurance Claim Validation")
    print("="*70 + "\n")
    
    print("🏢 Insurance company validates AI recommendation\n")
    
    chatbot = HealthcareAIChatbot()
    claim_text = "Patient prescribed ibuprofen 1200mg daily for pain management"
    
    print(f"📋 Claim: {claim_text}\n")
    print("🔍 Validating prescription...")
    
    verification = chatbot.verify_with_truthlayer(claim_text)
    
    if verification["verdict"] == "certified":
        print(f"\n✅ APPROVED - Claim verified")
        print(f"   Risk Level: {verification['risk_level'].upper()}")
        print(f"   Confidence: {verification['confidence']:.0%}")
        print(f"   Proof Hash: {verification['proof_hash'][:32]}...")
        print(f"\n   💰 Process claim automatically")
    else:
        print(f"\n⚠️ REVIEW REQUIRED")
        print(f"   Route to adjuster for manual review")
    
    print("\n" + "="*70 + "\n")


if __name__ == "__main__":
    print("\n🏥 TRUTHLAYER INTEGRATION EXAMPLES FOR HEALTHCARE AI\n")
    
    try:
        # Demo 1: Medical Chatbot
        demo_use_case_1_medical_chatbot()
        
        # Demo 2: Clinical Decision Support
        demo_use_case_2_clinical_decision_support()
        
        # Demo 3: Insurance Validation
        demo_use_case_3_insurance_validation()
        
        print("✅ All examples completed successfully!\n")
        print("💡 Integration is just 3 lines of code:")
        print("   1. Generate AI answer")
        print("   2. Call TruthLayer API to verify")
        print("   3. Show verified badge to user\n")
        
    except httpx.ConnectError:
        print("\n❌ ERROR: TruthLayer API not running!")
        print("   Start it with: python main.py")
        print("   Then run this script again\n")
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}\n")

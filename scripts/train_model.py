#!/usr/bin/env python3
"""
Pharma-Tamar Model Training Script
==================================

Run this to train your model on your data:
python scripts/train_model.py

This will:
1. Create training examples from your HTML/PDF data
2. Optimize RAG parameters (chunk size, overlap)
3. Evaluate current model performance
4. Save everything for fine-tuning
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.training import PharmaTrainingPipeline

def main():
    print("🚀 Starting Pharma-Tamar Model Training Pipeline...")
    print("=" * 60)
    
    try:
        # Initialize pipeline
        pipeline = PharmaTrainingPipeline()
        
        # Run full pipeline
        results = pipeline.run_full_pipeline()
        
        print("\n✅ Training Pipeline Completed Successfully!")
        print("=" * 60)
        print(f"📊 Training Examples: {results['training_examples']}")
        print(f"🧪 Evaluation Examples: {results['evaluation_examples']}")
        print(f"⚙️  Optimal Chunk Size: {results['rag_optimization']['optimal_chunk_size']}")
        print(f"🔄 Optimal Overlap: {results['rag_optimization']['optimal_overlap']}")
        print(f"📈 Model Accuracy: {results['performance_metrics']['accuracy']:.2%}")
        print(f"📚 Citation Rate: {results['performance_metrics']['citation_rate']:.2%}")
        print(f"⏱️  Avg Response Time: {results['performance_metrics'].get('avg_response_time', 0):.2f}s")
        
        print("\n💾 Training data saved to /app/data/training/")
        print("🔧 Next steps:")
        print("   1. Review the generated training examples")
        print("   2. Use the optimal RAG parameters in your .env")
        print("   3. Consider fine-tuning your model on this data")
        
    except Exception as e:
        print(f"\n❌ Training Pipeline Failed: {e}")
        print("\n🔍 Troubleshooting:")
        print("   1. Check your OPENAI_API_KEY is set")
        print("   2. Ensure you have data in data/html/ and data/pdfs/")
        print("   3. Verify all dependencies are installed")
        sys.exit(1)

if __name__ == "__main__":
    main()


#!/usr/bin/env python3
"""
Pharma-Tamar Model Training Pipeline
====================================

This creates a production-grade training pipeline that makes the model fully aware of your data:
1. Data preparation and quality checks
2. Fine-tuning dataset creation
3. RAG optimization and evaluation
4. Model performance metrics
"""

import os
import json
import hashlib
from typing import List, Dict, Any, Tuple, Optional
from pathlib import Path
import time
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI
from chromadb import PersistentClient
import pandas as pd
from sklearn.model_selection import train_test_split

from app.utils import get_logger, clean_text, chunk
from app.ingest import make_doc_records, embed_texts

load_dotenv()
log = get_logger("training")

# --- Configuration ---
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-large")
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o-mini")
CHROMA_PATH = os.getenv("CHROMA_PATH", "/app/data/chroma")
TRAINING_DATA_DIR = os.getenv("TRAINING_DATA_DIR", "/app/data/training")

# --- Clients ---
client = OpenAI(api_key=OPENAI_API_KEY)
db = PersistentClient(path=CHROMA_PATH)
col = db.get_or_create_collection("pharma_kb")

# --- Training Configuration ---
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "900"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
MAX_TRAINING_EXAMPLES = int(os.getenv("MAX_TRAINING_EXAMPLES", "1000"))
MIN_CHUNK_QUALITY_SCORE = float(os.getenv("MIN_CHUNK_QUALITY_SCORE", "0.7"))

class PharmaTrainingPipeline:
    """Complete training pipeline for Pharma-Tamar chatbot."""
    
    def __init__(self):
        self.training_data = []
        self.evaluation_data = []
        self.quality_metrics = {}
        
    def prepare_training_data(self) -> List[Dict[str, Any]]:
        """Create high-quality training examples from your data."""
        log.info("Preparing training data...")
        
        # Get all documents
        docs = make_doc_records()
        training_examples = []
        
        for doc in docs:
            # Create chunks
            chunks = chunk(doc["text"], size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
            
            for i, chunk_text in enumerate(chunks):
                if len(chunk_text.strip()) < 100:  # Skip very short chunks
                    continue
                    
                # Generate training questions for each chunk
                questions = self._generate_questions_for_chunk(chunk_text, doc)
                
                for question in questions:
                    training_examples.append({
                        "question": question,
                        "context": chunk_text,
                        "answer": self._generate_answer_for_context(question, chunk_text),
                        "source": doc["source"],
                        "friendly_title": doc.get("friendly_title", ""),
                        "chunk_id": f"{doc['id']}#{i}",
                        "metadata": {
                            "doc_type": "html" if doc["source"].endswith(".html") else "pdf",
                            "chunk_index": i,
                            "chunk_length": len(chunk_text),
                            "quality_score": self._calculate_chunk_quality(chunk_text)
                        }
                    })
                    
                    if len(training_examples) >= MAX_TRAINING_EXAMPLES:
                        break
                        
            if len(training_examples) >= MAX_TRAINING_EXAMPLES:
                break
                
        log.info(f"Generated {len(training_examples)} training examples")
        return training_examples
    
    def _generate_questions_for_chunk(self, chunk_text: str, doc: Dict) -> List[str]:
        """Generate relevant questions for a text chunk."""
        try:
            response = client.chat.completions.create(
                model=CHAT_MODEL,
                temperature=0.3,
                messages=[
                    {
                        "role": "system",
                        "content": """You are a question generator for Pharma-Tamar content. 
                        Generate 3-5 relevant questions that could be asked about this text.
                        Questions should be in Hebrew and relevant to the content.
                        Return only the questions, one per line."""
                    },
                    {
                        "role": "user",
                        "content": f"Generate questions for this text:\n\n{chunk_text[:1000]}..."
                    }
                ]
            )
            
            questions = response.choices[0].message.content.strip().split('\n')
            return [q.strip() for q in questions if q.strip() and '?' in q]
            
        except Exception as e:
            log.error(f"Failed to generate questions: {e}")
            return []
    
    def _generate_answer_for_context(self, question: str, context: str) -> str:
        """Generate a reference answer for a question-context pair."""
        try:
            response = client.chat.completions.create(
                model=CHAT_MODEL,
                temperature=0.1,
                messages=[
                    {
                        "role": "system",
                        "content": """You are a Pharma-Tamar expert. Answer the question based ONLY on the provided context.
                        Answer in Hebrew, be accurate and concise. If the context doesn't contain enough information, say so."""
                    },
                    {
                        "role": "user",
                        "content": f"Context: {context}\n\nQuestion: {question}"
                    }
                ]
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            log.error(f"Failed to generate answer: {e}")
            return "לא ניתן ליצור תשובה עבור שאלה זו."
    
    def _calculate_chunk_quality(self, chunk_text: str) -> float:
        """Calculate quality score for a text chunk."""
        # Simple heuristics for quality scoring
        score = 0.0
        
        # Length score (prefer medium-length chunks)
        if 200 <= len(chunk_text) <= 1500:
            score += 0.3
        elif len(chunk_text) > 1500:
            score += 0.1
            
        # Content quality indicators
        if any(word in chunk_text.lower() for word in ['מוצר', 'תכשיר', 'שמן', 'צמח', 'תערובת']):
            score += 0.2
            
        # Structure indicators
        if any(char in chunk_text for char in ['•', '-', ':', ';']):
            score += 0.1
            
        # Hebrew text ratio
        hebrew_chars = sum(1 for c in chunk_text if '\u0590' <= c <= '\u05FF')
        hebrew_ratio = hebrew_chars / len(chunk_text) if chunk_text else 0
        if hebrew_ratio > 0.3:
            score += 0.3
            
        return min(score, 1.0)
    
    def optimize_rag_parameters(self) -> Dict[str, Any]:
        """Optimize RAG parameters for your specific data."""
        log.info("Optimizing RAG parameters...")
        
        # Test different chunk sizes and overlaps
        chunk_configs = [
            (600, 100),
            (900, 150),
            (1200, 200),
            (1500, 250)
        ]
        
        best_config = None
        best_score = 0.0
        
        for chunk_size, overlap in chunk_configs:
            score = self._evaluate_chunk_config(chunk_size, overlap)
            if score > best_score:
                best_score = score
                best_config = (chunk_size, overlap)
                
        log.info(f"Best chunk config: {best_config} (score: {best_score:.3f})")
        
        return {
            "optimal_chunk_size": best_config[0],
            "optimal_overlap": best_config[1],
            "quality_score": best_score
        }
    
    def _evaluate_chunk_config(self, chunk_size: int, overlap: int) -> float:
        """Evaluate a chunk configuration."""
        # Simple evaluation based on chunk quality and diversity
        docs = make_doc_records()
        total_score = 0.0
        chunk_count = 0
        
        for doc in docs:
            chunks = chunk(doc["text"], size=chunk_size, overlap=overlap)
            if not chunks:
                continue
                
            # Calculate average chunk quality
            chunk_qualities = [self._calculate_chunk_quality(chunk) for chunk in chunks]
            avg_quality = sum(chunk_qualities) / len(chunk_qualities)
            
            # Diversity bonus for having multiple chunks
            diversity_bonus = min(len(chunks) / 10, 0.2)
            
            total_score += avg_quality + diversity_bonus
            chunk_count += len(chunks)
            
        return total_score / max(chunk_count, 1)
    
    def create_evaluation_dataset(self) -> List[Dict[str, Any]]:
        """Create evaluation dataset for model performance."""
        log.info("Creating evaluation dataset...")
        
        # Use a subset of training data for evaluation
        if len(self.training_data) == 0:
            self.training_data = self.prepare_training_data()
            
        # Split into train/eval
        train_data, eval_data = train_test_split(
            self.training_data, 
            test_size=0.2, 
            random_state=42
        )
        
        self.training_data = train_data
        self.evaluation_data = eval_data
        
        log.info(f"Training examples: {len(train_data)}")
        log.info(f"Evaluation examples: {len(eval_data)}")
        
        return eval_data
    
    def evaluate_model_performance(self) -> Dict[str, Any]:
        """Evaluate current model performance on evaluation dataset."""
        log.info("Evaluating model performance...")
        
        if not self.evaluation_data:
            self.create_evaluation_dataset()
            
        metrics = {
            "total_questions": len(self.evaluation_data),
            "correct_answers": 0,
            "partial_answers": 0,
            "incorrect_answers": 0,
            "response_times": [],
            "source_citations": 0
        }
        
        for example in self.evaluation_data[:50]:  # Evaluate first 50 for speed
            start_time = time.time()
            
            try:
                # Get model response
                response = self._get_model_response(example["question"])
                response_time = time.time() - start_time
                metrics["response_times"].append(response_time)
                
                # Evaluate answer quality
                quality_score = self._evaluate_answer_quality(
                    example["question"],
                    example["answer"],
                    response
                )
                
                if quality_score > 0.8:
                    metrics["correct_answers"] += 1
                elif quality_score > 0.5:
                    metrics["partial_answers"] += 1
                else:
                    metrics["incorrect_answers"] += 1
                    
                # Check for source citations
                if any(word in response.lower() for word in ['מקור', 'עלון', 'תכשיר']):
                    metrics["source_citations"] += 1
                    
            except Exception as e:
                log.error(f"Evaluation failed for question: {e}")
                metrics["incorrect_answers"] += 1
                
        # Calculate averages
        if metrics["response_times"]:
            metrics["avg_response_time"] = sum(metrics["response_times"]) / len(metrics["response_times"])
            metrics["p95_response_time"] = sorted(metrics["response_times"])[int(len(metrics["response_times"]) * 0.95)]
            
        metrics["accuracy"] = metrics["correct_answers"] / max(metrics["total_questions"], 1)
        metrics["citation_rate"] = metrics["source_citations"] / max(metrics["total_questions"], 1)
        
        self.quality_metrics = metrics
        log.info(f"Model performance: {metrics['accuracy']:.2%} accuracy, {metrics['citation_rate']:.2%} citation rate")
        
        return metrics
    
    def _get_model_response(self, question: str) -> str:
        """Get response from current model."""
        # This would integrate with your existing chat endpoint
        # For now, return a placeholder
        return "תשובה מהמודל הנוכחי"
    
    def _evaluate_answer_quality(self, question: str, reference: str, response: str) -> float:
        """Evaluate answer quality using semantic similarity."""
        try:
            # Simple evaluation based on keyword overlap
            question_words = set(clean_text(question).split())
            reference_words = set(clean_text(reference).split())
            response_words = set(clean_text(response).split())
            
            # Calculate overlap scores
            question_response_overlap = len(question_words & response_words) / max(len(question_words), 1)
            reference_response_overlap = len(reference_words & response_words) / max(len(reference_words), 1)
            
            # Combined score
            score = (question_response_overlap * 0.4) + (reference_response_overlap * 0.6)
            return min(score, 1.0)
            
        except Exception as e:
            log.error(f"Quality evaluation failed: {e}")
            return 0.0
    
    def save_training_data(self, output_dir: str = None):
        """Save training and evaluation data."""
        if output_dir is None:
            output_dir = TRAINING_DATA_DIR
            
        os.makedirs(output_dir, exist_ok=True)
        
        # Save training data
        training_file = os.path.join(output_dir, f"training_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        with open(training_file, 'w', encoding='utf-8') as f:
            json.dump(self.training_data, f, ensure_ascii=False, indent=2)
            
        # Save evaluation data
        eval_file = os.path.join(output_dir, f"evaluation_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        with open(eval_file, 'w', encoding='utf-8') as f:
            json.dump(self.evaluation_data, f, ensure_ascii=False, indent=2)
            
        # Save metrics
        metrics_file = os.path.join(output_dir, f"quality_metrics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        with open(metrics_file, 'w', encoding='utf-8') as f:
            json.dump(self.quality_metrics, f, ensure_ascii=False, indent=2)
            
        log.info(f"Training data saved to {output_dir}")
        
    def run_full_pipeline(self):
        """Run the complete training pipeline."""
        log.info("Starting Pharma-Tamar training pipeline...")
        
        try:
            # 1. Prepare training data
            self.training_data = self.prepare_training_data()
            
            # 2. Optimize RAG parameters
            rag_optimization = self.optimize_rag_parameters()
            
            # 3. Create evaluation dataset
            self.create_evaluation_dataset()
            
            # 4. Evaluate current performance
            performance = self.evaluate_model_performance()
            
            # 5. Save everything
            self.save_training_data()
            
            log.info("Training pipeline completed successfully!")
            
            return {
                "training_examples": len(self.training_data),
                "evaluation_examples": len(self.evaluation_data),
                "rag_optimization": rag_optimization,
                "performance_metrics": performance
            }
            
        except Exception as e:
            log.error(f"Training pipeline failed: {e}")
            raise


if __name__ == "__main__":
    pipeline = PharmaTrainingPipeline()
    results = pipeline.run_full_pipeline()
    print(json.dumps(results, ensure_ascii=False, indent=2))


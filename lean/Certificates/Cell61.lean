import Mathlib.Tactic

namespace Cell61.C0

-- Alkahest positivity certificate (sos, degree 2)
-- 0 <= A^2*s^2 + -2*A*B*c*s + B^2*c^2  for all real A, B, c, s

theorem alkahest_sos_identity (A : ℝ) (B : ℝ) (c : ℝ) (s : ℝ) :
    ((A : ℝ) ^ (2 : ℕ) * (s : ℝ) ^ (2 : ℕ) + (-2 : ℝ) * (A : ℝ) * (B : ℝ) * (c : ℝ) * (s : ℝ) + (B : ℝ) ^ (2 : ℕ) * (c : ℝ) ^ (2 : ℕ)) = (((-1 : ℝ) * (A : ℝ) * (s : ℝ) + (B : ℝ) * (c : ℝ)) ^ (2 : ℕ)) := by
  ring

theorem alkahest_nonneg (A : ℝ) (B : ℝ) (c : ℝ) (s : ℝ) :
    (0 : ℝ) ≤ ((A : ℝ) ^ (2 : ℕ) * (s : ℝ) ^ (2 : ℕ) + (-2 : ℝ) * (A : ℝ) * (B : ℝ) * (c : ℝ) * (s : ℝ) + (B : ℝ) ^ (2 : ℕ) * (c : ℝ) ^ (2 : ℕ)) := by
  rw [alkahest_sos_identity]
  positivity

end Cell61.C0

namespace Cell61.C1

-- Alkahest positivity certificate (putinar, degree 1)
-- 0 <= -1*C + 484811/1000000 and 0 <= C^2 + S^2 + -1 and 0 <= -1*C^2 + -1*S^2 + 1  ==>  0 <= -16/25*C^2 + -36/25*C + -16/25*S^2 + 36/25

theorem alkahest_positivstellensatz_identity (C : ℝ) (S : ℝ) :
    (((-16 : ℝ) / (25 : ℝ)) * (C : ℝ) ^ (2 : ℕ) + ((-36 : ℝ) / (25 : ℝ)) * (C : ℝ) + ((-16 : ℝ) / (25 : ℝ)) * (S : ℝ) ^ (2 : ℕ) + ((36 : ℝ) / (25 : ℝ))) = (((636701 : ℝ) / (371613400 : ℝ)) * ((4 : ℝ) * (S : ℝ) + (1 : ℝ)) ^ (2 : ℕ) + ((636701 : ℝ) / (371613400 : ℝ)) * ((-4 : ℝ) * (S : ℝ) + (1 : ℝ)) ^ (2 : ℕ) + ((636701 : ℝ) / (46451675 : ℝ)) * ((-2 : ℝ) * (C : ℝ) + (3 : ℝ)) ^ (2 : ℕ) + ((2370000 : ℝ) / (1858067 : ℝ)) * ((-1 : ℝ) * (C : ℝ) + ((484811 : ℝ) / (1000000 : ℝ))) * ((1 : ℝ)) ^ (2 : ℕ) + ((32275876 : ℝ) / (46451675 : ℝ)) * ((-1 : ℝ) * (C : ℝ) ^ (2 : ℕ) + (-1 : ℝ) * (S : ℝ) ^ (2 : ℕ) + (1 : ℝ)) * ((1 : ℝ)) ^ (2 : ℕ)) := by
  ring

theorem alkahest_nonneg (C : ℝ) (S : ℝ) (hg0 : (0 : ℝ) ≤ ((-1 : ℝ) * (C : ℝ) + ((484811 : ℝ) / (1000000 : ℝ)))) (_hg1 : (0 : ℝ) ≤ ((C : ℝ) ^ (2 : ℕ) + (S : ℝ) ^ (2 : ℕ) + (-1 : ℝ))) (hg2 : (0 : ℝ) ≤ ((-1 : ℝ) * (C : ℝ) ^ (2 : ℕ) + (-1 : ℝ) * (S : ℝ) ^ (2 : ℕ) + (1 : ℝ))) :
    (0 : ℝ) ≤ (((-16 : ℝ) / (25 : ℝ)) * (C : ℝ) ^ (2 : ℕ) + ((-36 : ℝ) / (25 : ℝ)) * (C : ℝ) + ((-16 : ℝ) / (25 : ℝ)) * (S : ℝ) ^ (2 : ℕ) + ((36 : ℝ) / (25 : ℝ))) := by
  rw [alkahest_positivstellensatz_identity]
  nlinarith [mul_nonneg hg0 (sq_nonneg ((1 : ℝ))), mul_nonneg hg2 (sq_nonneg ((1 : ℝ))), sq_nonneg ((-2 : ℝ) * (C : ℝ) + (3 : ℝ)), sq_nonneg ((-4 : ℝ) * (S : ℝ) + (1 : ℝ)), sq_nonneg ((4 : ℝ) * (S : ℝ) + (1 : ℝ))]

end Cell61.C1

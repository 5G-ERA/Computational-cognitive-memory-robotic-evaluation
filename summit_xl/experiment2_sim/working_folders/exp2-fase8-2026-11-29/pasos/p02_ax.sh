ssh-keyscan -t ed25519 <lan-ip> 2>/dev/null | ssh-keygen -lf -     # = SHA256:ClO5Kp…/7M, la del Mac
ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes $AX hostname       # Edge-5g-era

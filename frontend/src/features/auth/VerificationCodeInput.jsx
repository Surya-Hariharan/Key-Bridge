import React, { useState, useRef, useEffect } from 'react';

const VerificationCodeInput = ({ length = 6, onComplete, value = '', onChange }) => {
  const [otp, setOtp] = useState(value.split(''));
  const inputRefs = useRef([]);

  useEffect(() => {
    if (value) {
      setOtp(value.split(''));
    }
  }, [value]);

  useEffect(() => {
    if (onChange) {
      onChange(otp.join(''));
    }
    if (otp.every(digit => digit !== '') && onComplete) {
      onComplete(otp.join(''));
    }
  }, [otp, onComplete, onChange]);

  const handleChange = (index, e) => {
    const val = e.target.value;
    
    if (!/^\d*$/.test(val)) return;

    const newOtp = [...otp];
    newOtp[index] = val.slice(-1);
    setOtp(newOtp);

    if (val && index < length - 1) {
      inputRefs.current[index + 1]?.focus();
    }
  };

  const handleKeyDown = (index, e) => {
    if (e.key === 'Backspace' && !otp[index] && index > 0) {
      inputRefs.current[index - 1]?.focus();
    }
    if (e.key === 'ArrowLeft' && index > 0) {
      inputRefs.current[index - 1]?.focus();
    }
    if (e.key === 'ArrowRight' && index < length - 1) {
      inputRefs.current[index + 1]?.focus();
    }
  };

  const handlePaste = (e) => {
    e.preventDefault();
    const pastedData = e.clipboardData.getData('text').slice(0, length);
    
    if (!/^\d+$/.test(pastedData)) return;

    const newOtp = pastedData.split('');
    while (newOtp.length < length) {
      newOtp.push('');
    }
    setOtp(newOtp);
    
    const nextIndex = Math.min(pastedData.length, length - 1);
    inputRefs.current[nextIndex]?.focus();
  };

  return (
    <div className="flex items-center justify-center gap-3">
      {Array.from({ length }, (_, index) => (
        <input
          key={index}
          ref={(el) => (inputRefs.current[index] = el)}
          type="text"
          inputMode="numeric"
          maxLength={1}
          value={otp[index] || ''}
          onChange={(e) => handleChange(index, e)}
          onKeyDown={(e) => handleKeyDown(index, e)}
          onPaste={handlePaste}
          className="w-14 h-16 sm:w-16 sm:h-20 text-center text-3xl sm:text-4xl font-bold 
                   bg-gradient-to-br from-purple-50 to-indigo-50
                   border-2 border-purple-300 rounded-xl
                   focus:border-purple-600 focus:ring-4 focus:ring-purple-200
                   transition-all duration-200 ease-in-out
                   hover:border-purple-400 hover:shadow-lg
                   outline-none
                   text-transparent bg-clip-text 
                   bg-gradient-to-r from-purple-600 to-indigo-600"
          style={{
            WebkitTextFillColor: 'transparent',
            backgroundClip: 'text',
          }}
        />
      ))}
    </div>
  );
};

export default VerificationCodeInput;

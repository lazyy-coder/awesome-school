'use client';

import Link from 'next/link';
import { useRef, useState } from 'react';
import { todayInSeoul } from '../../../../../lib/seoul-date';

const fields = [
  { name: 'name', label: '이름', autoComplete: 'name', maxLength: 80, placeholder: '이름을 입력해 주세요' },
  { name: 'email', label: '이메일', type: 'email', autoComplete: 'email', maxLength: 254, placeholder: 'name@example.com' },
  { name: 'address', label: '주소', autoComplete: 'street-address', maxLength: 255, placeholder: '주소를 입력해 주세요' },
  { name: 'contact_date', label: '연락 가능일', type: 'date', hint: '한국 시간 기준으로 오늘부터 선택할 수 있어요.' },
];

function fieldError(input) {
  const value = input.value.trim();
  if (input.type === 'date') {
    if (input.validity.badInput || input.validity.rangeOverflow) return '올바른 날짜를 입력해 주세요.';
    if (!value) return '연락 가능일을 선택해 주세요.';
    if (value < todayInSeoul()) return '오늘 또는 이후 날짜를 선택해 주세요.';
  } else if (input.type === 'email') {
    if (!value) return '안내를 받을 이메일을 입력해 주세요.';
    const [local, domain] = value.split('@');
    if (input.validity.typeMismatch || local.startsWith('.') || local.endsWith('.') || local.includes('..')
      || (!domain?.includes('.') && domain?.toLowerCase() !== 'localhost')) {
      return '이메일 형식을 확인해 주세요. 예: name@example.com';
    }
  } else if (!value) {
    return input.name === 'name' ? '이름을 입력해 주세요.' : '주소를 입력해 주세요.';
  }
  return input.validity.valid ? '' : '입력한 내용을 확인해 주세요.';
}

export default function ApplicationForm({ endpoint, minDate, coursesUrl }) {
  const [pending, setPending] = useState(false);
  const [errors, setErrors] = useState({});
  const [receipt, setReceipt] = useState(null);
  const submissionKey = useRef(null);
  const [firstDate, setFirstDate] = useState(minDate);

  function checkField(input) {
    const error = fieldError(input);
    setErrors(previous => ({ ...previous, [input.name]: error ? [error] : undefined }));
  }

  async function submit(event) {
    event.preventDefault();
    if (pending) return;
    const form = event.currentTarget;
    const invalid = {};
    for (const { name } of fields) {
      const error = fieldError(form.elements[name]);
      if (error) invalid[name] = [error];
    }
    const firstInvalid = Object.keys(invalid)[0];
    if (firstInvalid) {
      setErrors(invalid);
      form.elements[firstInvalid].focus();
      return;
    }
    const values = Object.fromEntries(new FormData(form));
    setPending(true);
    setErrors({});
    try {
      submissionKey.current ??= crypto.randomUUID();
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Idempotency-Key': submissionKey.current },
        body: JSON.stringify(values),
      });
      const result = await response.json();
      if (response.ok) setReceipt(result.id);
      else {
        setErrors(result);
        const field = fields.find(({ name }) => result[name]);
        if (field) form.elements[field.name].focus();
      }
    } catch {
      setErrors({ detail: '신청 제출에 실패했습니다. 잠시 후 다시 시도해 주세요.' });
    } finally {
      setPending(false);
    }
  }

  if (receipt !== null) return (
    <div className="panel receipt">
      <div role="status">
        <span className="receipt-check" aria-hidden="true" />
        <h2>신청이 접수되었습니다</h2>
        <p>선택한 연락 가능일에 신청 안내를 보내드려요.</p>
        <p className="receipt-id">접수 번호 <strong>{receipt}</strong></p>
      </div>
      <Link href={coursesUrl} className="button full-button">교육 목록 보기</Link>
    </div>
  );

  return (
    <form className="panel application-form" method="post" noValidate onSubmit={submit} aria-busy={pending}>
      <h2>신청자 정보</h2>
      <div className="fields">
        {fields.map(({ name, label, type = 'text', autoComplete, maxLength, placeholder, hint }) => {
          const error = errors[name]?.[0];
          const description = [hint && `${name}-hint`, error && `${name}-error`].filter(Boolean).join(' ');
          return (
            <div key={name}>
              <label htmlFor={name}>{label}</label>
              <input
                id={name} name={name} type={type} required autoComplete={autoComplete} maxLength={maxLength} placeholder={placeholder}
                min={type === 'date' ? firstDate : undefined} max={type === 'date' ? '9999-12-31' : undefined}
                onFocus={type === 'date' ? () => setFirstDate(todayInSeoul()) : undefined}
                onBlur={event => checkField(event.currentTarget)}
                onChange={event => { if (error) checkField(event.currentTarget); }}
                aria-invalid={Boolean(error)}
                aria-describedby={description || undefined}
              />
              {hint && <p className="field-hint" id={`${name}-hint`}>{hint}</p>}
              {error && <p className="form-error" id={`${name}-error`}>{error}</p>}
            </div>
          );
        })}
      </div>
      {(errors.detail || errors.non_field_errors) && (
        <p className="form-error" role="alert">{errors.detail ?? errors.non_field_errors[0]}</p>
      )}
      <button className="button full-button" type="submit" disabled={pending}>{pending ? '신청 중…' : '교육 신청하기'}</button>
    </form>
  );
}

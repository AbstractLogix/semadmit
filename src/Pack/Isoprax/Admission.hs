{-# LANGUAGE OverloadedStrings #-}

-- | A local, immutable admission snapshot for guarded Isoprax pooling use.
--
-- This module verifies a candidate by reevaluating the exact request through
-- the registered Core pack. The returned token retains the parsed request and
-- verified decision. Consumers must present the same canonical request when
-- using the token, and receive the retained snapshot rather than their mutable
-- caller-side value.
module Pack.Isoprax.Admission
  ( Admission
  , AdmissionError (..)
  , verifyIsopraxAdmission
  , withAdmittedSnapshot
  )
where

import Core.Evaluator (evaluateRequest)
import Core.Identity (canonicalBytes)
import Core.Pack (PackRegistry)
import Core.Protocol (parseJsonBytes)
import Data.Aeson (Value (..))
import Data.Aeson.Key qualified as Key
import Data.Aeson.KeyMap qualified as KeyMap
import Data.ByteString (ByteString)
import Data.ByteString.Lazy qualified as LazyByteString

-- | The constructor is intentionally private. Call 'verifyIsopraxAdmission'
-- to create a value.
data Admission = Admission
  { retainedRequest :: Value
  , retainedRequestBytes :: LazyByteString.ByteString
  , retainedDecision :: Value
  }

data AdmissionError
  = InvalidRequest
  | NotAdmissible
  | SnapshotChanged
  deriving (Eq, Show)

-- | Recompute a candidate Isoprax decision and retain its immutable request
-- snapshot only when the result is admissible and byte-for-byte equivalent
-- under canonical JSON encoding to the Core result.
verifyIsopraxAdmission
  :: PackRegistry
  -> ByteString
  -> Value
  -> IO (Either AdmissionError Admission)
verifyIsopraxAdmission registry source candidate =
  case parseJsonBytes source of
    Left _ -> pure (Left InvalidRequest)
    Right request
      | not (isPoolRequest request) -> pure (Left InvalidRequest)
      | otherwise -> case (canonicalBytes request, canonicalBytes candidate) of
          (Right requestBytes, Right candidateBytes) -> do
            actual <- evaluateRequest registry source
            case canonicalBytes actual of
              Right actualBytes
                | actualBytes == candidateBytes && isAdmissibleDecision actual ->
                    pure
                      (Right
                        Admission
                          { retainedRequest = request
                          , retainedRequestBytes = requestBytes
                          , retainedDecision = actual
                          })
                | otherwise -> pure (Left NotAdmissible)
              Left _ -> pure (Left NotAdmissible)
          _ -> pure (Left InvalidRequest)

-- | Run a consumer only for the same canonical request that was verified.
-- The consumer receives the retained immutable request and decision, never
-- the caller's replacement value.
withAdmittedSnapshot
  :: Admission
  -> ByteString
  -> (Value -> Value -> IO result)
  -> IO (Either AdmissionError result)
withAdmittedSnapshot admission currentSource consume =
  case parseJsonBytes currentSource of
    Left _ -> pure (Left SnapshotChanged)
    Right current -> case canonicalBytes current of
      Left _ -> pure (Left SnapshotChanged)
      Right currentBytes
        | currentBytes /= retainedRequestBytes admission -> pure (Left SnapshotChanged)
        | otherwise ->
            Right <$> consume (retainedRequest admission) (retainedDecision admission)

isPoolRequest :: Value -> Bool
isPoolRequest (Object fields) =
  KeyMap.lookup (Key.fromText "pack") fields == Just (String "isoprax/0.1")
    && KeyMap.lookup (Key.fromText "operation") fields == Just (String "pool_predictions")
isPoolRequest _ = False

isAdmissibleDecision :: Value -> Bool
isAdmissibleDecision (Object fields) =
  KeyMap.lookup (Key.fromText "kind") fields == Just (String "decision")
    && case KeyMap.lookup (Key.fromText "payload") fields of
      Just (Object payload) ->
        KeyMap.lookup (Key.fromText "state") payload == Just (String "admissible")
      _ -> False
isAdmissibleDecision _ = False

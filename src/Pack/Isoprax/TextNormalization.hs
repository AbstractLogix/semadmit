module Pack.Isoprax.TextNormalization (asciiTrim, asciiLowerTrim) where

import Data.Text (Text)
import qualified Data.Text as Text

asciiTrim :: Text -> Text
asciiTrim = Text.dropAround isAsciiSpace
  where
    isAsciiSpace character = (character >= '\t' && character <= '\r') || character == ' '

asciiLowerTrim :: Text -> Text
asciiLowerTrim = Text.map lower . asciiTrim
  where
    lower character
      | character >= 'A' && character <= 'Z' = toEnum (fromEnum character + 32)
      | otherwise = character
